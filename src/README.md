# The source, by system

Each folder in `src/` covers one system of the game. It contains the system's code, headers, types, constants and data
declarations. The [architecture page](../docs/ARCHITECTURE.md) describes every file.

| Folder | Contents | Documentation |
|---|---|---|
| `actors/` | `player.c` contains Brian's behaviour, `player_model.c` the tables of his model, and `player_tables.c` his starting stats and animation tables. `npc_enemy.c` contains **the NPCs first, then the enemies**, including turns and move selection. `boss.c` contains the bosses and the story progress, and `model.c` animates and draws all of these models | [Brian](../docs/PLAYER.md), [people](../docs/NPCS.md), [monsters](../docs/MONSTERS.md), [model geometry](../docs/MODELS.md) |
| `audio/` | `sound.c` decides which song plays in each place and when a sound effect starts. `audio.c` carries out those requests: the audio thread, the music players and the sound-effect scripts | [Sound and music](../docs/AUDIO.md) |
| `battle/` | `encounter.c`: how a battle starts, proceeds and ends. `spells.c`: every spell, from casting to its effect | [Battles](../docs/BATTLE.md), [spells](../docs/SPELLS.md) |
| `cutscenes/` | `intro/`: the splash screens and the intro. `ending_text.c`: the ending's scenes. `epilogue/`. `staff_credits.c`. `scene2d.inc.c`: the engine for 2D scenes, compiled separately into the intro and the epilogue | [Presentation](../docs/PRESENTATION.md) |
| `graphics/` | `camera.c`, `lighting.c` (including the time of day), `shadow.c`, `effects.c`, `dust.c` (all particles), `screen_fade.c` | [The view](../docs/VIEW.md), [effects](../docs/EFFECTS.md) |
| `interface/` | All menus and on-screen text. `hud_items.c` contains **the HUD, then the inventory and item use**. `start_menu.c`. `save_menu.c`: the save pages and the save records. `title/`: the title screen. `pak_menu/`: the Controller Pak manager. `message.c`, `text.c` | [The interface](../docs/INTERFACE.md), [saves](../docs/SAVE.md) |
| `system/` | `main.c`: startup, the loop for each game mode, and frame construction. `boot.c`: thread startup. `controller.c`: controllers and the Controller Pak. `dma.c`: copies from ROM to RAM. `math.c`, `spline.c`, `overlay.c` | [Game flow](../docs/GAME_FLOW.md) |
| `world/` | `map.c` loads and draws maps. `map_tables.c` has a row for each map. `collision.c`: floors, walls and doors. `map_objects.c`: chests. `spirits.c`, `signs.c` | [Maps](../docs/MAPS.md), [movement](../docs/MOVEMENT.md) |
| `sched/`, `libultra/` | Nintendo SDK code: the sample scheduler and six library modules | [The platform](../docs/PLATFORM.md) |

Put new files of your own in `src/mods/` ([Adding files](../docs/NEW_FILES.md)).

**File names indicate the kind of content.**

| Name | Contents |
|---|---|
| `<module>.c`, `<module>.h` | A module's code and variables, and the header that declares its public interface |
| `*_tables.c` | Data tables read by the module of the same name; no code |
| `*_types.h` | The system's structures and constants. `common.h` includes all of them, so they are available in every C file |
| `*_ids.h` | Named constants for the game's numeric IDs: `MAP_DONDORAN`, `ITEM_FRESH_BREAD`, `SPELL_FIRE_BALL_1` |
| `*_data.h` | Declarations of the records that `./configure` extracts from your ROM into `assets/` |
| a folder inside a system's folder | An overlay: a program that the game loads only when needed, such as the title screen, the Controller Pak manager, the intro or the epilogue. Its functions are unavailable at other times |

<a id="where-to-change-what"></a>

## Where to start a change

| To change | Edit | Also consider |
|---|---|---|
| the song that plays in a place | `gMapBgmTable` in `audio/sound.c` | The game uses the first matching row, so a row for one room must come before the row for its map |
| a song itself | `assets/audio/songs/` | [Changing the audio](../docs/AUDIO.md#changing-the-audio) |
| the HUD | `interface/hud_items.c`, and the images in `assets/interface/hud/` | [Where everything is](../docs/INTERFACE.md) |
| a menu | `interface/start_menu.c`, `save_menu.c`, `title/title_menu.c` | The menus share one sheet of images. `interface/interface_data.h` declares it, together with the text of the save pages |
| which move an enemy selects | The move records in `assets/actors/monsters/shared/set_0/` to `set_5/`; the selection rule is `PickEnemyAIOption` in `actors/npc_enemy.c` | The distance at which a move is selected and the distance it can hit from are separate values |
| the range of a spell | Its record in `assets/battle/spells/`; the code in `battle/spells.c` | The change applies to everyone who casts it: [Changing a spell](../docs/SPELLS.md#changing-a-spell) |
| the colours or the shape of a model | Its `dl_` and `vtx_` files in `assets/` | Collision and hit distances are stored separately: [Modifying models](../docs/MODELS.md) |
| the number of items Brian can carry | `INVENTORY_SIZE` in `interface/interface_types.h`; the code in `interface/hud_items.c` | A save has room for 150 items: [To save more](../docs/SAVE.md#to-save-more) |
| the contents of a save | `interface/save_format.h`; `WriteSaveRecord` and `ReadSaveRecord` in `interface/save_menu.c` | Compatibility with existing saves |
| Brian's starting stats, or the experience needed for each level | `actors/player_tables.c` | [Growth](../docs/BATTLE.md#growth) |
| a room, its doors or its people | Its map's folder in `assets/world/maps/` | [Changing a map](../docs/MAPS.md#changing-a-map) |

To build and run a change, use `ninja`, then `python3 tools/n64crc.py build/eltail.jp.z64`. A modified build normally
reports `FAILED` because it differs from the original, but the ROM is written ([Building a modified
game](../docs/BUILDING.md#building-a-modified-game)).

<a id="before-you-look-for-something"></a>

## Before you search the source

- **`assets/` is not in the repository.** `./configure` creates it from your own ROM. It contains the maps, monsters,
  spells, text, images and sounds as editable files. [The game's data](../docs/ASSETS.md) explains how to edit a file
  and preserve the change.
- **A system can extend beyond its folder.** The battle code, for example, spans seven files in four folders, listed in
  [Battles](../docs/BATTLE.md#where-it-lives).
- **After changing a header or adding a variable,** run `python3 tools/bss_order.py fix`. The original compiler orders a
  file's uninitialised variables according to the declarations it has read, so a new declaration can move them. The
  original build, and a build with files in `src/mods/`, fail if the order changes
  ([Declarations](../docs/DECLARATIONS.md#for-contributors)).
