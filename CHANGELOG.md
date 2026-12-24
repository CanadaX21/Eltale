# Changelog

What changed in this repository, newest first. Every state listed builds the byte-identical Japanese ROM (SHA-1
`4161b5c100ec82b0241b20ca8f81366e23564ccb`) from the C, with all 530 tracked compiled C functions byte-matched.

Published versions: 1.0.1 is Snapshot 29, and 1.0 is Snapshot 28. The first version 1.0, which was published on 18
December 2026 and replaced the next day, is Snapshot 25.

## Snapshot 29, 2026-12-24: version 1.0.1, a guide to modifying models, clearer instructions, and corrections

The ROM still builds byte-identical, and the figures are unchanged. No function's code and no record's data changed. In
the C source, only comments changed, so if Git reports a conflict in a C file when you update, keep your code.
`./configure` writes the same files as in version 1.0, and edits that you saved with that version still apply.
[Updating](docs/BUILDING.md#updating) has the steps.

**New and rewritten guides**

- **[Modifying models](docs/MODELS.md)** is new. It explains how a model's parts, display lists and vertices work
  together, how to change a model's colours, and how to change its shape. Two examples edit the Were Hare: one recolours
  its body, the other lengthens its ears and adds a triangle. The guide also explains which values control a monster's
  size, collision radius and attack range, and why a new mesh does not change them.
- **[Building a modified game](docs/BUILDING.md#building-a-modified-game)** explains why a modified build ends with
  `FAILED`, how to update the boot checksum, and how to recognize a build that really failed.
- **[Updating](docs/BUILDING.md#updating)** is new. It has separate steps for a copy without changes, for one with your
  own changes, including edits to extracted files that Git does not track, and for one from before Snapshot 28.
- **The example in [Adding content](docs/ADDING_CONTENT.md) is complete.** It now gives every edit and every text. You
  draw the icon yourself. Previously some of the values were missing, and the instructions for sharing the change
  omitted `tools/n64crc.py`.
- **The README, the introductory pages and the guides for editing and adding content** have been rewritten where their
  wording was unclear or too compressed. The README now begins with what you can do and what you need for it.
- **The explanations of doors refer to each other.** [MOVEMENT.md](docs/MOVEMENT.md#doors) describes how the game finds
  a door and how Brian moves through it, and [GAME_FLOW.md](docs/GAME_FLOW.md#through-a-door) describes how the game
  changes rooms.
- **Sixteen section headings have clearer names,** such as [What each field of a monster's record
  affects](docs/MONSTERS.md#what-each-field-of-a-monsters-record-affects). Links to the old headings still work.

**Source and tools**

- **Comments for 31 functions** that had none, among them functions for Brian, spells, effects, the camera, the HUD and
  matrices.
- **Unidentified fields are described individually.** The comments on the `unk` fields in the headers now state which
  values the game stores in them and whether alignment could account for them. A field that no comment covers is only an
  alignment gap.
- **The asset index assigns scrolling textures to their maps.** The code selects these textures through a table, so two
  of them previously belonged to no map. `uses` now lists the maps that scroll them.
- **`read_past_by` includes display lists that nothing is known to draw.** They are marked `raw`. The catalogue's
  `schema` is still 3, and existing fields are unchanged.
- **[CATALOGUE.md](docs/CATALOGUE.md#the-index) explains the difference between `used_by` and `belongs_to`.**

**Corrections**

- **Modified builds can depend on the original order of the variables.** The pages said that only the original build
  does. A few functions write past the end of one variable into the next, and
  [DECLARATIONS.md](docs/DECLARATIONS.md#what-depends-on-the-order) lists the known cases. Run
  `python3 tools/bss_order.py fix` when a build names a file whose variables have moved. A build with files in
  `src/mods/` stops until you do.
- **The `unk` fields are not always 0.** [ASSETS.md](docs/ASSETS.md#how-the-records-are-written) stated that they are 0
  in every record except in five spells. Doors, entrances and map headers set some of them as well.
- **`MapDoor.unk1C` probably contains a model number.** On 67 of the 89 doors that set it, it equals the number of the
  door's model. No code reads it.
- **A change saved with version 1.0 names the record it belongs to.**
  [ASSETS.md](docs/ASSETS.md#after-an-update-of-this-repository) said that it does not. That is true only of changes
  saved with Snapshot 27 or earlier, which includes the first version 1.0. The page now also says that `save --all`
  skips songs and binary files without a message, and that `./configure` can refuse an edit that you save only after an
  update.
- **Spells of a larger monster.** [MONSTERS.md](docs/MONSTERS.md#a-larger-or-a-smaller-enemy) said that the reach of a
  spell does not depend on the size of its caster. That is approximately true of spells that start at the caster's
  middle or feet, but not of those that start in front of it or behind it. The page now describes these cases, including
  two spells that never touch Brian if their monster is enlarged by half.
- **The sparks of a staff's hit** fade over their last 7 frames, not 8 ([EFFECTS.md](docs/EFFECTS.md)).
- **NPC animations.** [NPCS.md](docs/NPCS.md) gives the complete count of those that the game never selects: 182 of 466.
- **Four paths** to folders and files that had moved are updated.

## Snapshot 28, 2026-12-19: version 1.0, the game's content by what it belongs to, and an index of it

The ROM still builds byte-identical, and the figures are unchanged. No function's code and no record's data changed.

- **`assets/` follows the game.** A monster, a boss, a person or a map has one folder, under its name:
  `assets/actors/monsters/were_hare/`, `assets/actors/people/melrode/edgar/`, `assets/world/maps/00_melrode/`. What
  several of them use is in a `shared/` folder beside them. Before, the folders were the blocks of the ROM.
  [docs/ASSETS.md](docs/ASSETS.md#what-configure-writes) lists them all.
- **An index says what belongs to what.** `.venv/bin/python3 tools/asset_index.py find were hare` names the monster's
  files, its records with their rows, what each of its animations is for, its moves and the rooms where it is met.
  `uses FILE` says which lists, records and code name a file and whose it is, before you change it. It covers 462 things
  and all 13,156 extracted files, and the asset catalogue holds it for programs
  ([docs/CATALOGUE.md](docs/CATALOGUE.md#the-index)). The catalogue's `schema` is still 3: nothing in it was renamed.
- **Every extracted file has a lasting identity,** and so has each of those 462 things. The 3,491 identities that
  pictures and palettes had are unchanged.
- **The changes you keep follow their files.** A change in `asset_patches/` now names the identity of its file and the
  records it changes. A later version can give a file another name or folder, or put a record into another file, and the
  change still finds it. Where its place is not certain, `./configure` stops and says so.
- **`./configure` stops over a song or a binary piece of yours** in the place of the original's. Before, it wrote the
  original over it.
- **`ninja` stops on a picture that does not fit what loads it.** A PNG of another size whose display list or record was
  not changed built without a word before, and the game drew slanted rows or a piece of the next picture. The message
  names the picture and what loads it. [A picture of another size](docs/ASSETS.md#a-picture-of-another-size) has the
  steps.
- **A correction to [docs/ASSETS.md](docs/ASSETS.md):** it said that each file of animation records is one model's. 7 of
  the 273 files hold the records of two, and 25 of the 212 models of monsters, bosses and people have theirs in more
  than one file.

**If you have changes of your own,** save your edits to files in `assets/` before you update. [A copy with your own
changes from before Snapshot 28](docs/BUILDING.md#a-copy-with-your-own-changes-from-before-snapshot-28) has the steps.
Most edits to text files that you save only afterwards, with `python3 tools/asset_patches.py migrate --write`, are
refused, and you would have to make them again. `./configure` puts the changes in `asset_patches/` back in the files'
new places. [After an update](docs/ASSETS.md#after-an-update-of-this-repository) has the details, and what to do with a
change that cannot be placed. C files of yours that include a file of `assets/` need its new path, which
`tools/asset_former_paths.tsv` gives by the old one.

## Snapshot 27, 2026-12-19: Everything of a system in one folder

The ROM still builds byte-identical, and the figures are unchanged. No function's code and no record's data changed. The
linked program is the same one: every loaded byte, and the address of every symbol.

- **A system's headers stand in its folder.** `include/` held 27 headers of its own; it has five now, which belong to no
  one system ([`include/README.md`](include/README.md)). What belongs to one system stands with its code: the sound
  banks' format in `src/audio/`, the save format and the items' names in `src/interface/`.
- **The folders follow what you may want to change.** The title screen and the Controller Pak manager are with the other
  menus in `src/interface/`. The intro, the ending, the epilogue and the staff credits are in `src/cutscenes/`. The
  tables of Brian's model are beside his code in `src/actors/`. `overlays/`, `ending/` and `brian_model/` are gone.
- **A folder inside a system's folder** is a program of its own, which the game loads only when it needs it:
  `interface/title/`, `interface/pak_menu/`, `cutscenes/intro/`, `cutscenes/epilogue/`.
- **A header's name says what it holds:** `*_types.h` a system's structures and constants, `*_ids.h` the names of the
  game's numbers, `*_data.h` the records that `./configure` writes to `assets/`.
- **Four mixed headers are divided by system.** `game_types.h` keeps the vectors and matrices; the rest of it, and
  `structs.h`, went to the systems' `_types.h` files. Each list of `ids.h` is a file of its own. Each variable of
  `variables.h` is declared in the header of the module that uses it.

| In Snapshot 25 (`0393e5b`, the state first tagged `v1.0`) | Now |
|---|---|
| `src/game/`, `include/game/`: `player`, `boss`, `boss_tables`, `boss_anims`, `model` | `src/actors/` |
| `enemy.c`, `enemy.h` | `src/actors/npc_enemy.c`, `npc_enemy.h` |
| `audio`, `sound`, `sound_ids.h` | `src/audio/` |
| `encounter`, `spells` | `src/battle/` |
| `ending_text`, `staff_credits` | `src/cutscenes/` |
| `camera`, `lighting`, `shadow`, `effects`, `dust`, `screen_fade` | `src/graphics/` |
| `start_menu`, `save_menu`, `message`, `text`, `save_format.h` | `src/interface/` |
| `hud.c`, `hud.h` | `src/interface/hud_items.c`, `hud_items.h` |
| `boot`, `main`, `dma`, `math`, `spline`, `controller`, `overlay` | `src/system/` |
| `map`, `collision`, `map_objects`, `spirits`, `signs` | `src/world/` |
| the tables in `sound.c` | `src/actors/player_tables.c`, `src/actors/npc_enemy_tables.c`, `src/world/map_tables.c` |
| `src/overlays/title/`, `pak_menu/` | `src/interface/title/`, `pak_menu/` |
| `src/overlays/intro/`, `epilogue/`, `scene2d.inc.c` | `src/cutscenes/` |
| `src/brian_model/brian_model.c`, `include/brian.h` | `src/actors/player_model.c`, `player_model.h` |
| `include/sched/nnsched.h` | `src/sched/nnsched.h` |
| `include/`: `maps.h`, `npcs.h`, `monster_sets.h`, `boss_files.h`, `spell_bank.h` | `src/world/map_data.h`; `src/actors/npc_data.h`, `monster_data.h`, `boss_data.h`; `src/battle/spell_data.h` |
| `interface_data.h`, `dialogue.h`, `title_data.h` | `src/interface/`, `src/interface/title/` |
| `ending_data.h`, `staff_credits_data.h`, `epilogue_data.h`, `scene2d.h` | `src/cutscenes/`, `src/cutscenes/epilogue/` |
| `audiobank.h` | `src/audio/` |
| `ids.h` | `src/world/map_ids.h`, `src/interface/item_ids.h`, `src/battle/spell_ids.h`, `src/actors/enemy_ids.h` |
| `game_types.h`, `structs.h`, `map_format.h`, `spell_burst.h`, `proj_material.h` | the systems' `_types.h`, which `common.h` includes |
| `variables.h`, `included_data.h` | the headers of the modules |

**If you have changes of your own:** commit them, then merge or rebase as usual. Git follows the files to their new
places. Three kinds of change can need your hand:
- a change inside the old `sound.c`: Git takes `map_tables.c` for that file. In a merge, take the new version
  (`git checkout --theirs src/world/map_tables.c`) and make your change again in `sound.c` or in the file that has the
  table now;
- a line in `ids.h`, `game_types.h`, `structs.h` or `variables.h`: it goes into the file that the table above names;
- an `#include` line that you added beside one that changed: keep both, with the new names.

For files of your own in `src/mods/` this rewrites the `#include` lines, from Snapshot 25 as from Snapshot 26. It also
fits the changes you keep in `asset_patches/` to the new files, because a patch quotes the lines around its place:

```sh
sed -i -E \
  -e 's#"(game|overlays/[a-z_]+)/(title|pak_menu)\.h"#"interface/\2/\2.h"#' \
  -e 's#"(game|overlays/[a-z_]+)/(intro|epilogue)\.h"#"cutscenes/\2/\2.h"#' \
  -e 's#"(game|ending)/(ending_text|staff_credits)\.h"#"cutscenes/\2.h"#' \
  -e 's#"game/(boot|main|dma|math|spline|controller|overlay)\.h"#"system/\1.h"#' \
  -e 's#"game/(audio|sound|sound_ids)\.h"#"audio/\1.h"#' \
  -e 's#"game/(map|collision|map_objects|spirits|signs)\.h"#"world/\1.h"#' \
  -e 's#"game/(player|boss|boss_tables|boss_anims|model)\.h"#"actors/\1.h"#' \
  -e 's#"game/enemy\.h"#"actors/npc_enemy.h"#' -e 's#"game/hud\.h"#"interface/hud_items.h"#' \
  -e 's#"game/(encounter|spells)\.h"#"battle/\1.h"#' \
  -e 's#"game/(camera|lighting|shadow|effects|dust|screen_fade)\.h"#"graphics/\1.h"#' \
  -e 's#"game/(start_menu|save_menu|message|text)\.h"#"interface/\1.h"#' \
  -e 's#"(game/)?save_format\.h"#"interface/save_format.h"#' -e 's#"audiobank\.h"#"audio/audiobank.h"#' \
  -e 's#"(interface_data|dialogue)\.h"#"interface/\1.h"#' -e 's#"title_data\.h"#"interface/title/title_data.h"#' \
  -e 's#"(ending_data|staff_credits_data|scene2d)\.h"#"cutscenes/\1.h"#' \
  -e 's#"epilogue_data\.h"#"cutscenes/epilogue/epilogue_data.h"#' -e 's#"brian\.h"#"actors/player_model.h"#' \
  -e 's#"maps\.h"#"world/map_data.h"#' -e 's#"npcs\.h"#"actors/npc_data.h"#' -e 's#"spell_bank\.h"#"battle/spell_data.h"#' \
  -e 's#"monster_sets\.h"#"actors/monster_data.h"#' -e 's#"boss_files\.h"#"actors/boss_data.h"#' \
  -e 's#^.include "ids\.h"#\#include "world/map_ids.h"\n\#include "interface/item_ids.h"\n\#include "battle/spell_ids.h"\n\#include "actors/enemy_ids.h"#' \
  -e '/^.include "(game_types|structs|variables|map_format|spell_burst|proj_material)\.h"/d' \
  $(find src/mods asset_patches -name '*.[ch]' -o -name '*.patch')
```

A file that uses one of the tables that left `sound.c` (`gMapTable`, `gMonsterSets`, `gXPTable` and their like) also
needs `"world/map_tables.h"`, `"actors/npc_enemy_tables.h"` or `"actors/player_tables.h"`, and one that uses a variable
of the old `variables.h` (`gFrames`, `gOverlaySlot`) the header of its module. Headers in `include/mods/` still work; a
new one can stand beside its C file. `./configure` names a kept change that no longer fits.

**Corrected:** `tools/gfx_census.py static` had left out the display lists of segment 1 since their names changed.

## Snapshot 26, 2026-12-19: The source by system; pages that start with what you want to change

The ROM still builds byte-identical, and the figures are unchanged. No function's code and no record's data changed. The
linked program is the same one: every loaded byte, and the address of every symbol, but for one dummy variable that the
new files make unnecessary.

### The source by system

- **`src/` has a folder for each system of the game,** and each module's header stands beside its C file.
  [`src/README.md`](src/README.md) says what is where and where common changes begin.
- **Two files are named for both things they hold:** `npc_enemy.c` (the people, then the enemies) and `hud_items.c` (the
  HUD, then the inventory and the use of items). Each stays one file, because the ROM does not show that the original
  had two ([Architecture](docs/ARCHITECTURE.md#the-source-files)).
- **The game's tables left `sound.c`.** The maps' headers, the monster sets, the experience tables and others stood in
  its data. They are files of their own beside the code that reads them: `player_tables.c`, `npc_enemy_tables.c` and
  `map_tables.c`.

Where each file went, and how to bring changes of your own along, is in the entry above, which took the same step for
the headers.

### The pages

- **[Audio](docs/AUDIO.md), [monsters](docs/MONSTERS.md) and [the interface](docs/INTERFACE.md)** begin with a table of
  what you may want to change, the file to open and where to read on.
- **[Methodology](docs/METHODOLOGY.md#how-it-was-made)** says first what the way this source was made means for how far
  each kind of statement can be relied on.
- **[Porting](docs/PORTING.md#two-images-of-the-rom)** describes the two images of the ROM in use. Their code is the
  same; the files are not.
- **[Architecture](docs/ARCHITECTURE.md#the-source-files)** explains how the ROM shows where an original file ended, and
  where it does not.
- **Credits** stand in one place, [CREDITS.md](CREDITS.md).

**Corrected:**
- comments in `eltail.jp.yaml` named files by ROM offsets that this repository does not use;
- two headers and [BATTLE.md](docs/BATTLE.md) placed the bits of `gGameState` in the wrong header; they are in
  `src/system/main.h`;
- the comment at `PickEnemyAIOption` spoke of a move's reach where the code compares its range, and `SelectEnemyAction`,
  the enemy's walk toward Brian, had no description;
- the delay before a song changes was called `fade` in `UpdateBGMDelay` and `FindMapBGM`;
- [MONSTERS.md](docs/MONSTERS.md#what-toolscombatpy-is) said that an enemy's walk keeps to about one unit of the tool's
  path; the farthest seen was 3.2 units off for a moment.

## Snapshot 25, 2026-12-18: The game's data in the source's own names; files of your own; a repository to find your way in

The ROM still builds byte-identical, and the figures for the main image are unchanged. Three things are new.

### The data in the source's own names

Each of the 8,909 compiled files of generated data gives the same bytes, addresses and symbols as before; one is new.

A row of the extracted data used to read `{ 7, 2, 2, 0x00, 6, … }`. It reads
`{ 7, NPC_TALK_ITEM, NPC_KIND_WANDERS, 0, ITEM_MINT_LEAVES, … }` now. An [independent
reader](docs/METHODOLOGY.md#how-it-was-made) first worked out what the fields mean without the names, then read the
names against the code; what was found wrong or unclear is put right.

- **`include/ids.h`** names the 36 maps, 26 items, 77 spells, 67 monsters and 8 bosses. The identifiers are the English
  names of the pages: the official ones of Quest 64's US release, where the same thing has one there, but for eight
  ([below](#english-names-that-differ-from-quest-64s)). Each line quotes the game's own Japanese name beside it, and
  [tools/world_names.tsv](tools/world_names.tsv) holds the evidence for each name. `tools/ids.py check` compares every
  line with the name the built ROM holds;
- **kinds, flags and codes** are written with the names the code tests: how a door opens (`DOOR_THROUGH | DOOR_PULL`),
  what a spell does to each status (`AGILITY_SCALE_X4`), what a placed model is (`MODEL_KIND_WATER`). The code's own
  last numbers of this sort have names too: the title screen's states, the Controller Pak manager's, the errors of the
  pak, the formats of the dust;
- **`tools/record_columns.tsv`** says, for every whole number in every record, what it is: a quantity, the number of a
  row in another table, a name, a set of bits, something another field decides, or a field that nothing reads. It names
  the fields that are read only where another says so, and may hold a number all the same. A field or a value it does
  not cover stops the extraction;
- **an angle's unit** stands beside its name over every table, since the game holds some in radians and others in
  degrees;
- **a count follows its array** wherever the array stands. 362 arrays have their length in their header for it, and the
  compiler stops on a row too many. Before, a model added to a room was never set on the floor unless a number in
  another file was raised too;
- **where a record names a row of another table by its number,** that table's rows carry their numbers. A door that says
  model 49 can be followed to row 49;
- the few values that stay numbers are listed there with the reason: bits and kinds that no code tells apart.

To the compiler a name and its number are the same, so an edit may use either.

**The last raw pieces** that the game loads are source: the maps' three day palettes and the palette that turns each
frame are PNG pictures (`assets/day_palettes/`, `assets/rotating_palette/`), the dark edge of a message window is a
picture, and the frame's viewport is a record. `tools/check_raw_pieces.py` gives the reason for every piece that stays
binary, and fails on one without.

**Variables that had an address for a name** have real ones, 114 of them, where the source already said what they were.
Some older names said the wrong thing and changed as well, functions, fields and file names among them. The old and the
new names: [below](#names-changed-with-this-entry). `INVENTORY_SIZE` is one number now, where the code had 149, 150
and 151.

**If you keep changes in `asset_patches/`:** a text change made against the older files will usually stop `./configure`,
which names it and leaves it as it is. [docs/ASSETS.md](docs/ASSETS.md#when-a-kept-change-no-longer-fits) says how to
carry it over. Pictures and sounds are not affected, but for Sylph's, whose folder has a new name
([below](#english-names-that-differ-from-quest-64s)).

**Corrected:**
- a boss's camera record is one camera setup; it was described as two, the second of them never used;
- `SpellDef`'s two fields for a flying spell's start were called a place. They are the speed and the direction it is
  thrown with;
- a level of a status effect is a code and not a strength: 3 halves the agility that 2 multiplies by four;
- six fields described as amounts are read by no code (`MonsterBaseData.currHP` and `currMP` among them: a battle starts
  both at `maxHP`);
- room 13 of Dondoran Castle belongs to the World of Mammon;
- the hud's slide was described with "in" and "out" the wrong way round;
- the 40 x 13 picture of the message window is the word "Name" before the speaker's name, not a plate behind it.

**Found on the way:** rooms 10.1 and 11.0 have floor that names a camera setup they do not have, outside the walls that
keep Brian in ([docs/VIEW.md](docs/VIEW.md)).

### Files of your own

Until now a change could be made to what the game has. What it does not have had no place: the build took a new C file
for a fault in the game's own.

- **`src/mods/`** takes C files that become a part of the main program, behind the game's own. **`src/mods/blocks/`**
  takes files that become blocks of the ROM of their own, with a place in RAM, and may hold pictures taken from PNGs.
  The folder says that a file is new; there is no list to enter it in, and `eltail.jp.yaml` goes on describing the
  original ROM alone.
- **[docs/NEW_FILES.md](docs/NEW_FILES.md)** (new) follows one complete example, a picture on the HUD, and says what
  each step of it rests on: the compiler, the block and the address its names are made for, the copy from the ROM, the
  picture's formats, the places in the game that new code can be called from and what it finds there, and how much room
  there is in RAM, in the ROM and in a frame. The example was seen in an emulator, in a room, after a change of place
  and in a battle.
- **What a 37th map would need** is on the same page: every table with a row for each map, every table that is searched
  for the map, what the kind of place decides. It is read from the code. None has been built.
- **The original's files are checked as before** in such a build: the order of their variables has to pass in place of
  the ROM's checksum, and the link stops when a block no longer fits. Without files of your own nothing changes.
- `tools/asset_patches.py` names the page that helps when a kept change no longer fits.

### The repository as a visitor meets it

- **A new [README](README.md):** what this is, what it is for, how complete it is, how to build it, and the pages sorted
  by what you want to know. What it used to hold beside that has pages of its own:
  **[docs/BUILDING.md](docs/BUILDING.md)** (every step, what to do when a build does not match, how to see that the ROM
  comes from this source) and **[docs/REPOSITORY.md](docs/REPOSITORY.md)** (the folders, and what each tool is for). The
  table of what to look for where is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), which also gives each source
  file's ROM offset.
- **[docs/README.md](docs/README.md)** is the documentation's home page: ways in by what you want to do, a line on every
  page, in eight groups by subject, and how a page is laid out. Every page leads up to it and names its group.
- **Corrections are welcome** as GitHub issues.
- **`include/game_types.h`**, until now `quest_types.h`: the 100 types and their constants that the game's modules
  share, sorted by subject in twenty sections. Its headings had been the file names of another game's decompilation. Ten
  types lost a struct tag that was only an address. If you have files of your own that include the old name, change it
  there.
- **Every source file says in its first lines what it holds,** and which page tells more. So does every module's header,
  and the hundred functions that the pages name most say at their definition what they do; `configure`, `configure.py`
  and `first_diff.py` say what they do.
- **The programs that are loaded only at times** have their source in one folder, `src/overlays/`: `title/`, `intro/`,
  `epilogue/` and `pak_menu/`, and beside them the 2D scene engine that the intro and the epilogue share,
  `scene2d.inc.c` (until now `src/title_overlay/`, `src/intro_overlay/`, `src/epilogue_overlay/`, `src/pak_menu_module/`
  and `src/scene2d/`). Their pictures keep their folders in `assets/`, so a kept change to one still applies.
  [docs/REPOSITORY.md](docs/REPOSITORY.md) says why Brian's model's tables, `src/brian_model/`, are source.
- **`first_diff.py`** compares a ROM that has grown, too; it had stopped with an error on one. Two options are gone that
  called programs this repository does not have.
- **The pages open alike:** what the subject is in the game, what the page gives, where the rest is, and how its
  statements are known. Every page with five sections or more lists them, and [docs/WORLD_INDEX.md](docs/WORLD_INDEX.md)
  links to each map. [docs/ASSETS.md](docs/ASSETS.md#changing-a-file-and-keeping-the-change) follows one change from
  beginning to end, with what the tools print. [docs/METHODOLOGY.md](docs/METHODOLOGY.md) says who made this and how,
  what an independent reading is, and once for all what "read from the code", "counted", "measured" and "inferred" mean
  here, what the repository holds of the game, and how the game's data was found: by walking the ROM from the tables
  that the code reads. The pages no longer send you to a tool that is not here. Sections of the same kind have the same
  name on every page, and about a hundred sentences that had grown too long are several now, with nothing they said left
  out.
- **This changelog** is numbered, and gives the day each snapshot was published.
- **[CREDITS.md](CREDITS.md)** says each thing once, and names what was missing: where `first_diff.py` comes from, who
  matched `count_digits`, the form in which the compiler is downloaded, the emulator, the recompiler.

### English names that differ from Quest 64's

The pages, the source and the tools go by Quest 64's official English names, as before. Eleven are this project's own
now, where Quest 64's does not say what the thing is, or spells it in a way that hides it.
[docs/WORLD.md](docs/WORLD.md#names) gives the reason for each, and keeps apart what can be looked up in the two games
from what is our reading of the Japanese. [tools/world_names.tsv](tools/world_names.tsv) holds all the names side by
side, so each old one can still be found.

| Quest 64 | This project | In the source |
|---|---|---|
| Holy Plain (lettered "Holy Plan" on its map) | Holy Plains | `MAP_HOLY_PLAINS` |
| Shilf | Sylph | `BOSS_SYLPH`, `SPELL_SYLPH_LASER`, `gSylphAnims`, `assets/boss_sylph/` |
| Seagoing Ship, in its list of saves | Pirate Ship | |
| Celine's Bell | Siren's Bell | `ITEM_SIRENS_BELL` |
| Replica | Replica Doll | `ITEM_REPLICA_DOLL` |
| Eletale's Book | Eletale Book | `ITEM_ELETALE_BOOK` |
| Scare Crow | Scarecrow | `MONSTER2_SCARECROW` |
| Blood Jell | Blood Gel | `MONSTER2_BLOOD_GEL` |
| Thunder Jell | Thunder Gel | `MONSTER4_THUNDER_GEL` |
| Grand Abbott | Grand Abbot | |
| no name of its own | Connor Fortress, for room 31.1 | |

**Only Sylph's names were in an earlier snapshot.** Every name that began with gShilf begins with gSylph now
(`gSylphAnims`, `gSylphName` and the rest), the rest of each as it was, and the folder `assets/boss_shilf/` is
`assets/boss_sylph/`, with the block `boss_sylph`. If you keep changes to a file in that folder,
[docs/ASSETS.md](docs/ASSETS.md#when-a-kept-change-no-longer-fits) says how to carry them over: a picture only has to be
moved, a text change is made again.

### Tried out on twelve tasks

An [independent reader](docs/METHODOLOGY.md#how-it-was-made) got nothing but this repository and twelve tasks, eight
changes to the game and four parts of a port, and wrote down for each what to change, where, and what follows from it.
All twelve can be done from what is here. Two of the changes were built from its notes as they stood and played in an
emulator. What had misled it, or was missing, is put right:

- **A boss in another room** ([docs/MONSTERS.md](docs/MONSTERS.md#moving-a-boss-or-adding-one)). Beigis is set down
  again as his fight begins, so his placement alone does not move him. No page had said so. An arena need not fit
  between the walls, as the page had it. The example there, Beigis one room earlier, is one of the two that were played.
- **200 items** ([docs/SAVE.md](docs/SAVE.md#to-save-more)). The example has its whole code now, and is the other that
  was played: a save of the original game loads, and the original game loads the new one.
- **A room as a plan:** `python3 tools/world.py plan 30.5` (new) draws a room from above, with its walls, its floor, its
  doors, its people and chests and its fight spots, and lists them with their places.
- **A new door, a moved wall** ([docs/MAPS.md](docs/MAPS.md#what-a-change-to-a-room-affects)): where a door's trigger
  lies to its leaf, and what has to change in the mesh that is drawn, with the box by which the game leaves it out.
- **How many records each of a map's lists has** ([docs/MAPS.md](docs/MAPS.md#the-map-file)), by a field or by a rule,
  held against all 36 maps; and what a 64-bit machine needs to load them
  ([docs/PORTING.md](docs/PORTING.md#what-no-compiler-shows)).
- **The colour of daylight** ([docs/VIEW.md](docs/VIEW.md#changing-the-view)). Daylight is brighter than white, so a
  moderate change of its colours shows in the shadows alone.
- **A larger enemy that strikes and throws** ([docs/MONSTERS.md](docs/MONSTERS.md#a-larger-or-a-smaller-enemy)), and
  **another spell on Brian's buttons** ([docs/SPELLS.md](docs/SPELLS.md#a-new-spell)).
- **For a port:** how to show more pictures than the game has steps without changing its battles, what a renderer may
  draw in another order ([docs/VIEW.md](docs/VIEW.md#for-a-port)), and what else counts on a Controller Pak
  ([docs/SAVE.md](docs/SAVE.md#for-a-port)).

### Two checks of the observation kit put right

`first_turns` ([docs/OBSERVING.md](docs/OBSERVING.md)) could fail on the untouched game, in Snapshot 24 as well. In
ordinary fights it holds an enemy's walk, and then its place in every frame of its move, against `tools/combat.py`.

- **The move.** For an enemy that stands between two others, the last bit of a sum decides which of them pushes it. The
  tool rounded otherwise than the game does, so it could expect the enemy several units from where it was. Now it does
  the game's own single-precision sums (`path_in_fight`).
- **The walk.** An enemy that comes up against another one beside a wall cannot go round it and creeps along the wall.
  The tool's walk had no walls and let it go on, 27 units nearer to Brian in one fight. Now it has them (`wall_poll`).
- **Still a prediction.** The tool is told how the walk and the move began, and where the others stood in each frame,
  even where the enemy had pushed them. It is not told where the enemy itself went. `combat.py check` has a case of each
  from the original game.
- **The probe's limits are as they were,** and so is every figure in the pages' tables. One rarer thing can still make
  it fail on the untouched game, a lobbed spell up a slope: [docs/OBSERVING.md](docs/OBSERVING.md) describes it.
- **[docs/BATTLE.md](docs/BATTLE.md#what-the-enemies-do)** says what becomes of an enemy between two others, and of one
  between another and a wall. A port that rounds these sums another way can have the first stand somewhere else.

### Names changed with this entry

For source or notes of your own that use the old ones.

<details><summary>Variables (135)</summary>

| Old | New |
|---|---|
| `D_80092FF0` | `__osFinalrom` |
| `D_8006CD0C` | `__osShutdown` |
| `D_8006F570` | `gArctanHalfPi` |
| `D_8006F578` | `gArctanMinusHalfPi` |
| `D_8006F580` | `gAtan2HalfPi` |
| `D_8006F588` | `gAtan2MinusHalfPi` |
| `D_8006F598` | `gAtan2PiAdded` |
| `D_8006F590` | `gAtan2PiSubtracted` |
| `D_803ABA2C` | `gBeigisName` |
| `D_803AB9E0` | `gBossAnimTablesCopy` |
| `D_803ABA38` | `gBossNamesCopy` |
| `D_80061DE8` | `gBoxEdgeTexture` |
| `D_80061A50` | `gBoxFillTexture` |
| `gQuillPalette` | `gBoxPalette` |
| `D_800616D0` | `gBoxTextureImages` |
| `D_800616E4` | `gBoxTextures` |
| `D_10000A0` | `gBrianSetupDL` |
| `D_8007A9E0` | `gBrianStatsExp` |
| `D_8007AA04` | `gBrianStatsSpiritLevel` |
| `D_80061DF8` | `gChoiceCursorTexture` |
| `D_D37700` | `gDialogueSignsRom` |
| `gDoorAnimAlt` | `gDoorAnimPull` |
| `gDoorAnimTable` | `gDoorAnimPush` |
| `gDoorAnim4` | `gDoorAnimSlide` |
| `D_80061650` | `gEmptySlotLabel` |
| `D_800616B4` | `gEmptyWindowOrder` |
| `D_80210800_E26DC0` | `gEpilogueBackdropPictures` |
| `D_8022BB1C` | `gEpilogueClipHeight` |
| `D_8022BB18` | `gEpilogueClipWidth` |
| `D_8022BB10` | `gEpilogueClipX` |
| `D_8022BB14` | `gEpilogueClipY` |
| `D_803ABA1C` | `gFargoName` |
| `D_801E0000` | `gFieldSharedBuffer` |
| `D_800C3E30` | `gFramedPuffTexture0` |
| `D_800C3C30` | `gFramedPuffTexture1` |
| `D_800C3A30` | `gFramedPuffTexture2` |
| `D_1000010` | `gFrameSetupDL` |
| `D_80100000` | `gGameplayCommonBuffer` |
| `D_800690B8` | `gGaugeBackLeft` |
| `D_80068EB0` | `gGaugeBackPalette` |
| `D_800695A8` | `gGaugeBackRight` |
| `D_8006B6E0` | `gGaugeFillLeft` |
| `D_8006B4D8` | `gGaugeFillPalette` |
| `D_8006BBD0` | `gGaugeFillRight` |
| `D_80069CA0` | `gGaugeRingLeft` |
| `D_80069A98` | `gGaugeRingPalette` |
| `D_8006A2C8` | `gGaugeRingRight` |
| `D_8006AAF8` | `gGaugeShadeLeft` |
| `D_8006A8F0` | `gGaugeShadePalette` |
| `D_8006AFE8` | `gGaugeShadeRight` |
| `D_803ABA24` | `gGuiltyName` |
| `D_8010FE00` | `gInteriorsCommonBuffer` |
| `D_802684BC_E2269C` | `gIntroClipHeight` |
| `D_802684B8_E22698` | `gIntroClipWidth` |
| `D_802684B0_E22690` | `gIntroClipX` |
| `D_802684B4_E22694` | `gIntroClipY` |
| `D_80212300_DCC4E0` | `gIntroCues` |
| `D_802122C8_DCC4A8` | `gIntroDecalModeDL` |
| `D_802122E0_DCC4C0` | `gIntroEnvModeDL` |
| `D_8006CC78` | `gIntroFirstFrameDone` |
| `D_8006CC7C` | `gIntroPakChecked` |
| `D_80212930_DCCB10` | `gIntroSprites` |
| `D_8008C1B8` | `gItemIconCache` |
| `D_8004F4C0` | `gItemMenuBobPhase` |
| `D_8008C1A4` | `gItemStickTravel` |
| `D_1000388` | `gItemTextSetupDL` |
| `D_803AB9A8` | `gMammonBaseDataAlias` |
| `D_803ABA34` | `gMammonName` |
| `D_10000E8` | `gMapSetupDL` |
| `D_80067090` | `gMenuBgTexture0` |
| `D_80067898` | `gMenuBgTexture1` |
| `D_800680A0` | `gMenuBgTexture2` |
| `D_800688A8` | `gMenuBgTexture3` |
| `D_80061B50` | `gNameLabelTexture` |
| `D_803ABA10` | `gNeptyName` |
| `D_800CAE68` | `gProjPalette0` |
| `D_800CB068` | `gProjPalette1` |
| `D_800CB268` | `gProjPalette2` |
| `D_800CB468` | `gProjPalette3` |
| `D_80061D58` | `gQuillTexture` |
| `gSavePromptHand` | `gSavePromptChoice` |
| `gSaveFloatingRest` | `gSaveWaterRests` |
| `D_2008A40` | `gSegment2LookAtX` |
| `D_2008A50` | `gSegment2LookAtY` |
| `D_2000000` | `gSegment2Matrices` |
| `D_2000040` | `gSegment2OrthoMtx` |
| `D_2000080` | `gSegment2ViewMtx` |
| `D_1000230` | `gShadowQuadVtx` |
| `D_1000270` | `gShadowSetupDL` |
| `D_803ABA18` | `gSylphName` |
| `gEnvTimers0` | `gSmokeTimers0` |
| `gEnvTimers1` | `gSmokeTimers1` |
| `gEnvTimersAdded` | `gSmokeTimersAdded` |
| `gEnvTimersLast` | `gSmokeTimersLast` |
| `D_803ABA00` | `gSolvaringName` |
| `gSpellSpawnOffsets` | `gSpellLaunchDirections` |
| `gSpellSpawnRadii` | `gSpellLaunchSpeeds` |
| `gSpellCollisionHandlers` | `gSpellTouchHandlers` |
| `D_80061660` | `gTextSpeedFactors` |
| `D_8020F200_DAE720` | `gTitleMenuStarted` |
| `gFloatingRestPositions` | `gWaterRestPtr` |
| `gFloatingRests` | `gWaterRests` |
| `gFloatingSwayDivX` | `gWaterSwayDivX` |
| `gFloatingSwayDivY` | `gWaterSwayDivY` |
| `gFloatingSwayDivZ` | `gWaterSwayDivZ` |
| `gFloatingSwayPhases` | `gWaterSwayPhases` |
| `gFloatingSwaySpeeds` | `gWaterSwaySpeeds` |
| `D_80061668` | `gWindowPlacements` |
| `gYesNoHandPositions` | `gYesNoQuillPositions` |
| `D_803ABA08` | `gZelseName` |
| `D_8000031C` | `osAppNMIBuffer` |
| `D_8006CD00` | `osClockRate` |
| `D_8000030C` | `osResetType` |
| `D_8020F6B4_E25C74` | `sBackdropDone` |
| `D_8020F6A4_E25C64` | `sBackdropFirstAlpha` |
| `D_8020F6AC_E25C6C` | `sBackdropFirstFade` |
| `D_8020F6A0_E25C60` | `sBackdropFrame` |
| `D_8020F69C_E25C5C` | `sBackdropScroll` |
| `D_8020F6A8_E25C68` | `sBackdropSecondAlpha` |
| `D_8020F6B0_E25C70` | `sBackdropSecondFade` |
| `D_80276F44_E31124` | `sIntroFrameCount` |
| `D_80277074_E31254` | `sIntroSkipFade` |
| `D_80277078_E31258` | `sIntroSkipped` |
| `D_80212260_DCC440` | `sNoPakChoice` |
| `D_80277082_E31262` | `sNoPakChoiceStep` |
| `D_80277080_E31260` | `sNoPakLastDir` |
| `D_80212258_DCC438` | `sNoPakPage` |
| `D_8021225C_DCC43C` | `sNoPakRow` |
| `D_80277081_E31261` | `sNoPakRowStep` |
| `D_8021226C_DCC44C` | `sOtherPakChoice` |
| `D_80277085_E31265` | `sOtherPakChoiceStep` |
| `D_80277083_E31263` | `sOtherPakLastDir` |
| `D_80212264_DCC444` | `sOtherPakPage` |
| `D_80212268_DCC448` | `sOtherPakRow` |
| `D_80277084_E31264` | `sOtherPakRowStep` |

</details>

<details><summary>Functions (23)</summary>

| Old | New |
|---|---|
| `ApplyStatusSlot5` | `ApplyStatus_AgilityScale` |
| `ApplyStatusSlot2` | `ApplyStatus_AttackUp` |
| `ApplyStatusSlot10` | `ApplyStatus_DefenceScale` |
| `ApplyStatusSlot1` | `ApplyStatus_Drain` |
| `ApplyStatusSlot3` | `ApplyStatus_Immobile` |
| `ApplyStatusSlot4` | `ApplyStatus_MoveScale` |
| `ApplyStatusSlot9` | `ApplyStatus_MpAbsorb` |
| `ApplyStatusSlot7` | `ApplyStatus_Revealed` |
| `ApplyStatusSlot0` | `ApplyStatus_Shrunk` |
| `ApplyStatusSlot6` | `ApplyStatus_Silence` |
| `ApplyStatusSlot11` | `ApplyStatus_Slot11` |
| `ApplyStatusSlot8` | `ApplyStatus_SpellBarrier` |
| `func_8020E9C8_E24F88` | `Epilogue_DrawBackdrop` |
| `ResetPuffTimers` | `ResetSmokeTimers` |
| `SpellEffect_DamageClearStats` | `SpellEffect_DamageCure` |
| `SpellMovement0` | `SpellMove_Flies` |
| `SpellMovement1` | `SpellMove_Stays` |
| `SpellOrigin_Ahead` | `SpellOrigin_AheadRight` |
| `SpellCollision2` | `SpellTouch_Landed` |
| `SpellCollision0` | `SpellTouch_Near` |
| `SpellCollision1` | `SpellTouch_Sure` |
| `UpdateEnvironmentObjects` | `UpdateSmokeSource` |
| `UpdatePuffTimers` | `UpdateSmokeTimers` |

</details>

<details><summary>Fields (10)</summary>

| Old | New |
|---|---|
| `CameraSetup.view.x, .y, .z` | `CameraSetup.fieldOfView, .nearPlane, .farPlane` |
| `HudImage.unkC` | `HudImage.height` |
| `MapModelData.tile_flags` | `MapModelData.tileRange` |
| `MonsterBaseData.aiScriptNumber` | `MonsterBaseData.aiOptionCount` |
| `SpellBurstDef.arg, .land_arg, .hit_arg` | `SpellBurstDef.color, .land_color, .hit_color` |
| `SpellDef.on_hit` | `SpellDef.flags` |
| `SpellDef.spawn_pattern` | `SpellDef.launchDirection` |
| `SpellDef.spawn_radius` | `SpellDef.launchSpeed` |
| `SpellDef.auto_hit` | `SpellDef.touchMode` |
| `Submap.unk10[2]` | `Submap.entranceCount (u16)` |

</details>

<details><summary>Constants (21)</summary>

| Old | New |
|---|---|
| `FLYING` | `BODY_FLYING` |
| `MAMMON` | `BODY_LAST_BOSS` |
| `ON_GROUND` | `BODY_ON_GROUND` |
| `BRIAN_ANIM_DOOR_FLAG1` | `BRIAN_ANIM_DOOR_PULL` |
| `BRIAN_ANIM_DOOR` | `BRIAN_ANIM_DOOR_PUSH` |
| `BRIAN_ANIM_DOOR_KIND3` | `BRIAN_ANIM_DOOR_SWINGS` |
| `DOOR_NEEDS_KEY` | `DOOR_NEEDS_ITEM` |
| a door's kind 1, 2, 3, 4 in bits 8 to 11 of its flags | `DOOR_PASSAGE, DOOR_THROUGH, DOOR_SWINGS, DOOR_SLIDES` |
| `DOOR_ALONG_MODEL` | `DOOR_PULL` |
| `DOOR_REFUSES_KEY` | `DOOR_REFUSES_ITEM` |
| `MAP_DUNGEON` | `MAP_IS_DUNGEON` |
| `MAP_FIELD` | `MAP_IS_FIELD` |
| `MAP_INTERIOR` | `MAP_IS_INTERIOR` |
| `MAP_TOWN` | `MAP_IS_TOWN` |
| `MODEL_KIND_ENVIRONMENT` | `MODEL_KIND_SMOKE` |
| `MODEL_KIND_FLOATING` | `MODEL_KIND_WATER` |
| `MODEL_KIND_FLOATING_2` | `MODEL_KIND_WATER_2` |
| `MODEL_KIND_FLOATING_3` | `MODEL_KIND_WATER_3` |
| `SCENE2D_CUE_HOLD2` | `SCENE2D_CUE_HOLD_HIDDEN` |
| `SPELL_MOVE_CLINGS` | `SPELL_MOVE_STAYS_2` |
| `SPELL_ORIGIN_AHEAD` | `SPELL_ORIGIN_AHEAD_RIGHT` |

</details>

<details><summary>Types (3)</summary>

| Old | New |
|---|---|
| `CameraValues [8][2] (gBossCameraSetups)` | `CameraSetup [8]` |
| `EnvTimer` | `SmokeTimer` |
| `SpellCollisionHandler` | `SpellTouchHandler` |

</details>

<details><summary>Songs (27)</summary>

| Old | New |
|---|---|
| `SONG_MAP28` | `SONG_BARAGOON_TUNNEL` |
| `SONG_MAP26` | `SONG_BLUE_CAVE` |
| `SONG_MAP26_ROOM3` | `SONG_BLUE_CAVE_2` |
| `SONG_MAP29` | `SONG_BOIL_HOLE` |
| `SONG_MAP11` | `SONG_BRANNOCH_AND_MOOR` |
| `SONG_MAP30` | `SONG_BRANNOCH_CASTLE` |
| `SONG_MAP31` | `SONG_CONNOR_FOREST` |
| `SONG_MAP31_ROOM1` | `SONG_CONNOR_FORTRESS` |
| `SONG_MAP26_ROOM2` | `SONG_CRYSTAL_VALLEY` |
| `SONG_MAP27` | `SONG_CULL_HAZARD` |
| `SONG_MAP09` | `SONG_DINDOM_DRIES` |
| `SONG_MAP01` | `SONG_DONDORAN` |
| `SONG_MAP14` | `SONG_DONDORAN_CASTLE` |
| `SONG_MAP02` | `SONG_FIELDS` |
| `SONG_MAP32` | `SONG_GLENCOE_FOREST` |
| `SONG_MAP15` | `SONG_HOUSES` |
| `SONG_MAP12` | `SONG_ISLE_OF_SKYE` |
| `SONG_MAP04` | `SONG_LARAPOOL` |
| `SONG_MAP08` | `SONG_LIMELIN` |
| `SONG_MAP21` | `SONG_LIMELIN_CASTLE` |
| `SONG_MAP00` | `SONG_MELRODE` |
| `SONG_MAP13` | `SONG_MELRODE_MONASTERY` |
| `SONG_MAP35` | `SONG_NEPTYS_LAIR` |
| `SONG_MAP06` | `SONG_NORMOON` |
| `SONG_MAP10` | `SONG_SHAMWOOD` |
| `SONG_MAP25` | `SONG_SKYE_AND_SHIP_ROOMS` |
| `SONG_MAP34` | `SONG_WORLD_OF_MAMMON` |

</details>

<details><summary>Files in `assets/` (5)</summary>

| Old | New |
|---|---|
| `ui_quill_palette` | `ui_box_palette` |
| `ui_gauge_palette_0, ui_gauge_0a, ui_gauge_0b` | `ui_gauge_back_palette, ui_gauge_back_left, ui_gauge_back_right` |
| `ui_gauge_palette_2, ui_gauge_2a, ui_gauge_2b` | `ui_gauge_fill_palette, ui_gauge_fill_left, ui_gauge_fill_right` |
| `ui_gauge_palette_3, ui_gauge_3a, ui_gauge_3b` | `ui_gauge_ring_palette, ui_gauge_ring_left, ui_gauge_ring_right` |
| `ui_gauge_palette_1, ui_gauge_1a, ui_gauge_1b` | `ui_gauge_shade_palette, ui_gauge_shade_left, ui_gauge_shade_right` |

</details>

## Snapshot 24, 2026-12-17: What else a change to the game's data affects

The ROM still builds byte-identical, and the figures for the main image are unchanged. This snapshot changes twenty
pages, the comments of fifteen source files, one symbol's note, and the one line of `tools/save_format.json` that copies
a comment. No code, data format or build step changes.

Until now the pages said what the records are and how to change one. They did not say what else a change moves, and much
of the game agrees only because its data was made to agree: an enemy's size sets the distance from which it attacks, a
room's walls are drawn apart from its floor, a door's animation begins at a place that the code holds as a number. Each
family's page now says, field by field, what follows from a change by itself, what stays as it was, and what has to be
changed with it. [docs/ASSETS.md](docs/ASSETS.md#what-else-a-change-affects) leads to them all:

- **Monsters and bosses** ([docs/MONSTERS.md](docs/MONSTERS.md#changing-a-monster)): every field of a record and of its
  moves, what grows with a monster's scale and what does not, its animations, a new monster, a boss moved, a ninth boss.
- **Spells** ([docs/SPELLS.md](docs/SPELLS.md#changing-a-spell)): every field, a new spell, and why Brian has no free
  place for a sixteenth of an element. Their colours: [docs/EFFECTS.md](docs/EFFECTS.md#changing-the-effects).
- **Rooms** ([docs/MAPS.md](docs/MAPS.md#changing-a-map)): floors, walls, placed models, doors, chests, signs, spirits,
  inns and fights; a new room. What a camera or a light moves besides the picture:
  [docs/VIEW.md](docs/VIEW.md#changing-the-view).
- **People** ([docs/NPCS.md](docs/NPCS.md#changing-an-npc)), and **Brian**
  ([docs/PLAYER.md](docs/PLAYER.md#changing-brian),
  [docs/MOVEMENT.md](docs/MOVEMENT.md#changing-movement-and-collision)): the places and the frames that the code repeats
  from his animations, his proportions, his speed.
- **Items, windows and menus** ([docs/INTERFACE.md](docs/INTERFACE.md#changing-the-interface)), and **the save**
  ([docs/SAVE.md](docs/SAVE.md#to-save-more)), with an inventory of 200 items as the example.
- **The ending, the credits and the overlays' scenes** ([docs/PRESENTATION.md](docs/PRESENTATION.md#changing-a-scene)).

For a port, [docs/PORTING.md](docs/PORTING.md) lists ten places where the game reads storage as another type or past its
own end, and what goes wrong in each on a host. The host compiler's figures and the table of what the game's data is
built from are measured again on this source.

**Found on the way:** two enemies can fall to one cast, and the end of the battle waits for the hit reaction of one of
them only. The other can be removed before it has given its experience and stone ([docs/BATTLE.md](docs/BATTLE.md), "How
a battle ends"). This is read from the code and was not seen running.

**Corrected:**
- with the 32-bit stub, five of the 51 game units still fail on a 64-bit host, not four; on 64-bit Linux a matrix takes
  128 bytes there, not 64;
- the binary pieces hold no address; the page had them keep pointers as numbers. Four small ones are pieces the game
  loads: two sets of palettes, a viewport and the colour of a message window's edge;
- docs/ARCHITECTURE.md said that about 600 of the game's functions are identical to Quest 64's. The count took in the
  SDK's library. The page now says that the two games share much of their code, and gives no count;
- the source has seven matching hacks, not four;
- the intro's code would fade its music at the scene's frame 7,680, but the scene ends at 7,511, so it never does;
- the states of the Start menu and of the save pages have names; a page said they were still numbers;
- an enemy's recovery after a cast lasts `hold` frames past the end of its animation;
- comments: what bit 0 of a door's flags says; the floating models' sway, which was called the speed of a texture; the
  enemies' landing burst, which uses one stage of its record; `gNpcs`, which holds the room's people.

How it was checked: the statements were worked out from the code and counted over the data of the whole game, and a page
says so where a change was also tried in a build. An independent reading worked out the effects of a list of changes
from the source alone, before it saw these pages, and then read them against the source.

## Snapshot 23, 2026-12-16: How the original game draws its picture

The ROM still builds byte-identical, and the figures for the main image are unchanged. This snapshot changes ten pages,
the comments of ten source files and one symbol's note. No code, data format or build step changes.

Until now the pages gave the order of a frame, the camera and the graphics commands. They did not say why a figure or an
effect looks as it does on the screen. Now they do, so that someone who changes the drawing, or writes it again, can
work from them:

- **What a draw finds** ([docs/VIEW.md](docs/VIEW.md)). Many things take a setting that an earlier draw left: the
  lights, the fog, the way they cover the picture, an opacity. The page has them by kind of thing, with how each kind
  meets what is already drawn. Nothing is sorted from back to front: the order of drawing alone decides what a
  see-through thing lies over.
- **The light** ([docs/VIEW.md](docs/VIEW.md)). The game loads a second, brighter set of lights as it starts drawing
  Brian, and everything drawn after him keeps it: the people, the monsters, and the see-through scenery too. A spell
  darkens the place and the sky to a quarter for as long as it flies, and not the people. Also there: the sky, the fog
  as distances, the following camera and the fight's shots, and what the game decides and what the N64 does.
- **How a figure is put together** ([docs/NPCS.md](docs/NPCS.md)): how the parts of a model become its matrices, for
  Brian, the people, the monsters and the bosses.
- **The shadows and the effects** ([docs/EFFECTS.md](docs/EFFECTS.md)): how an effect gets its colour, whose ring is
  which, and what a boss's move draws.
- **The HUD and the menus** ([docs/INTERFACE.md](docs/INTERFACE.md)): where the parts stand, when they show and how they
  move.
- **The placed models of the maps, by kind,** and what moves them ([docs/MAPS.md](docs/MAPS.md)).
- **Corrected:**
  - a battle's rings float 5 units above the ground; the pages had them lie on it;
  - the HUD's gauges leave the screen while a message is open; the page had the HUD always there;
  - the markers for a spirit, an object and a sign stand over Brian, not over the thing;
  - the colour that monsters take from the draws before them is always black: what they take, and what shows, is an
    opacity;
  - an effect script runs beside 13 of the bosses' 17 spells, not beside each;
  - the item bar's cursor is a quill, not a hand; four of the maps' see-through models are opaque, not three.

How it was checked: the settings of every draw in 84 captured frames of the original game agree with the page; from the
page's text alone, the matrices of 160 of 168 figures come out as the game's own, and the other eight had just changed
their animation. What is read from the code and was not seen running says so.

## Snapshot 22, 2026-12-16: The original game's monsters, bosses and spells as a reference

Also: the battle's algorithms, written out.

The ROM still builds byte-identical, and the figures for the main image are unchanged. This snapshot adds two pages, a
tool and eight probes for the observation kit. It gives names to settings in two headers and corrects comments and
pages. No data format or build step changes, and the C compiles to the same code.

- **The combat reference.** Until now the pages explained the rules of a battle, but not what is in one. Two pages now
  say so, and their tables are written from the game's own records:
  - **[docs/MONSTERS.md](docs/MONSTERS.md)** has the 67 monsters and the 8 bosses: their strength, size and rewards,
    where each is met and in what company, every move, how an enemy picks between them, and from where each move can
    touch Brian.
  - **[docs/SPELLS.md](docs/SPELLS.md)** has the 77 spells: what each takes and does, how it travels, how far it reaches
    and in how many frames, who casts it, and the six items that cast one.
- **The battle's algorithms, as short pseudocode,** for anyone who changes them or writes them again. Each is in one
  place, and the other pages lead to it:
  - how a spell is created, steered, pulled down, stopped by the ground and tested for a touch
    ([docs/SPELLS.md](docs/SPELLS.md#how-a-spell-travels));
  - one frame of a battle; how an enemy picks a move, walks, is pushed out of others and turns; the phases of a move;
    the hit reaction; a boss's push ([docs/BATTLE.md](docs/BATTLE.md));
  - how every model's animation is sampled, and how its root's movement moves the actor
    ([docs/PLAYER.md](docs/PLAYER.md#how-the-game-loads-selects-and-plays-an-animation)).
- **What it shows about the original game:**
  - **An enemy's choice of a move is not tied to that move's reach.** 25 of the 128 moves are picked at some distances
    from which they cannot touch a Brian who stands still, four of them by about half a unit or less. Each was also seen
    to miss in the original game from such a distance. Nothing shows that this was not meant, and Quest 64 has the same
    ranges.
  - **Many fights begin with turns that cannot hurt him.** 40 of the 67 monsters can be placed where nothing in their
    first turn can touch him.
  - **An enemy's animation carries it,** as it walks, as it strikes and as it only stands. A move counts from wherever
    the enemy's swaying had it, so the same move can reach from one moment and not from the next.
  - **Mammon needs a floor.** Without one he sinks, and after some 1,100 frames drawing him stops the game. Nothing in
    the original is known to take him there, but a changed game could.
  - **Some settings do nothing.** Two bits of the moves' flags, one of the monsters', two of the spells' and several
    fields are set in the data and read by no code. The pages say what was searched.
- **For tools and for anyone who changes the game: `tools/combat.py`.** It reads the records from a build, changed or
  not, and works out every flight and every walk by the original's rules: which of your changed moves can still reach,
  for example, before you play them. It gives everything as JSON. It reads changed data but not changed code, and the
  page says what it simplifies.
- **Names for settings the code tests** (`include/structs.h`, `include/quest_types.h`): how a spell moves, what the
  ground does to it, how it touches and falls, and when an enemy moves with its animation. The settings no code reads
  say so at their fields.
- **Eight more probes for the observation kit** ([docs/OBSERVING.md](docs/OBSERVING.md)), which run your original ROM in
  ares: every move of the monsters and of the bosses from chosen distances, the first turns of ordinary fights, a new
  game's first fights with nothing written, Brian's 58 battle spells, the items' spells, the staff's two swings, and the
  settings no code reads.
- **Corrected:**
  - **[docs/BATTLE.md](docs/BATTLE.md)** gave the drawn ring of a turn as the limit an actor is held to. The limit is on
    the actor's centre, and the drawn ring is larger. Brian is held to it strictly, an enemy one step late.
  - **[docs/PLAYER.md](docs/PLAYER.md)** said that a model's parts are drawn from the animation's keys, and left out the
    exception: an enemy or a boss is drawn without its root's movement over the ground, because the game moves its place
    itself. Brian is drawn so only while he goes through a door's model or picks something up.
  - **The places of two songs** in `include/game/sound_ids.h`: map 18's rooms 0 to 4 are in Larapool, and map 25's first
    two are a house on the Isle of Skye.
  - **`tools/world.py quest64`** ended with an error when its file was not the US release of Quest 64. It now says so.
  - **The observation kit** read a room's list of random fights in rooms that have none, a boss's room for one. That
    could freeze the emulator. None of the published probes went there.
  - **The probe `carried_input`** took the first battle that began for the one it waits for, and could fail by chance.
    It now sets an unsuitable one aside, notes it, and starts over, each time a little later, so that a try does not
    simply repeat the one before.

## Snapshot 21, 2026-12-13: The original game's world as a reference

Its places, people and items, and the order of its story.

The ROM still builds byte-identical, and the figures for the main image are unchanged. This snapshot adds two pages, a
tool and three probes for the observation kit. It also corrects comments in five files of the source. No code, data
format or build step changes.

- **The world reference.** Until now the pages explained how the game loads a map, takes Brian through a door or runs a
  character, but not which places, people and items the game has. Two pages now say so, and their tables are written
  from the game's own records:
  - **[docs/WORLD.md](docs/WORLD.md)** describes the places and how they join, what opens the way from the first room to
    the last, the people and what talking to them does, every item with its effect and all its sources, the chests, the
    spirits and the signs.
  - **[docs/WORLD_INDEX.md](docs/WORLD_INDEX.md)** lists all 258 rooms of the 36 maps with what is in each, and all 157
    placed characters.
  - **Names** are the game's own Japanese, with the official English of Quest 64's US release beside them. A name that
    comes from neither is marked.
- **What it shows about the original game:**
  - **The order of the story follows from the data.** The doors that test an item, the bosses that stand in the way and
    the walls inside the rooms leave exactly one thing to do at each step. Seven of the eight bosses have to be beaten
    on the way to the last one, and five of the six key items are needed. The sixth, the Fire Ruby, opens a second way
    between two places that are both open already.
  - **A list of doors alone gives a wrong route.** Walls split nine rooms into parts that only other rooms join, and six
    bosses stand across the only way to a door.
  - **There is a point of no return.** From 30.4 in Brannoch Castle a door leads into Beigis's part of the castle. No
    door, Wings or spell leads back from there. A defeat does, but only if Brian last rested before that door.
  - **A state that stops the game.** Brian set down exactly on a character stops it, because the push that keeps them
    apart divides by the distance between them (seen in ares). None of the places where the game sets him down is on
    one, and a new entrance or character must not be either ([docs/MOVEMENT.md](docs/MOVEMENT.md)).
  - **The way can be walked.** In the ares emulator Brian went from a new game to Mammon through the 95 doors of the
    shortest route, with the stick alone. The bosses' defeats and the items they drop were supplied and random fights
    were held off, so this was a walk and not a play-through.
  - **Eltale's world is nearly Quest 64's.** The page lists the differences found between the two games' tables: for
    example, the monastery's way out is two rooms shorter here, and five chests hold something else. Only the US release
    was compared, and the page says what was left out.
- **For tools and for anyone who changes the game: `tools/world.py`.**
  - It gives everything on the two pages as JSON, with the same room and map numbers the source uses.
  - Run on a changed build, it says whether the doors, the bosses and the walls still connect a new game to the last
    boss, and where the way ends if they do not. That is a model of the connections. It does not show that a changed
    game can be finished.
  - It can compare the same tables with your own US Quest 64 ROM.
  - The names the build does not hold as text are in `tools/world_names.tsv`, each with its source and its evidence.
- **Three more probes for the observation kit** ([docs/OBSERVING.md](docs/OBSERVING.md)), which run your original ROM in
  ares: `key_doors` tries the 19 doors that test an item, without it and with it; `hidden_spirit` takes the spirit that
  stands behind a gap exactly as wide as Brian; `story_route` walks the 95 doors (it takes about an hour, so it runs
  only when named).
- **Corrected:**
  - **Place names in the source's comments.** Map 25's first two rooms are a house on the Isle of Skye, not the pirate
    ship (`symbol_addrs.txt`). Map 32 is Glencoe Forest, not Windward Forest (`include/game/sound_ids.h`). Map 18 is not
    all West Carmagh: its rooms 0 to 4 are in the town of Larapool (`symbol_addrs.txt`, `eltail.jp.yaml`,
    `include/maps.h`, `src/game/sound.c`).
  - **[docs/MEMORY.md](docs/MEMORY.md)** said that the typed sources keep images in `u64` arrays. Only some do. The page
    now says what keeps an image on an 8-byte boundary, and which images do not start on one in the original.
  - **[docs/AUDIO.md](docs/AUDIO.md)** and the next entry here said that cursor sounds 7 video frames apart all play.
    The time between them is not what decides: a sound starts only if its last instance has stopped. After 7 frames it
    nearly always has, but not always, and then the new sound is lost: one of twelve, in 12 of 86 runs. The observation
    kit's `title_sounds` required all twelve, so it could report a failure where the game had none. It now reads the
    state the game tests at every request, and checks that the sound plays exactly when the last one has stopped.
- **Moved:** the table of the doors that test an item is now in WORLD.md, with the places' and items' names. It was in
  [docs/GAME_FLOW.md](docs/GAME_FLOW.md), by number only.
- **Where to find it:** the README, [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and the pages on maps, characters,
  items and adding content lead to the new pages.

## Snapshot 20, 2026-12-13: An optional kit that runs the original game and checks what the pages say

Also: a new defect of the original, and the ROM map's open questions brought up to date.

The ROM still builds byte-identical, and the figures for the main image are unchanged. This snapshot adds the kit,
changes the documentation and adds two comments to the source. No code, data format or build step changes.

- **The observation kit** ([docs/OBSERVING.md](docs/OBSERVING.md), `tools/observe/`). Most of what the pages say about
  the game's behaviour was read from its code. Some of it was measured by running the original game, in runs nobody else
  could repeat. The kit makes such runs repeatable: it starts your own copy of the original ROM in the ares emulator,
  stops it at chosen points through ares's debugger, and compares what it finds with what the pages say.
  - **It has 18 probes.** Each prints the statement it checks and how the game was brought to that state: from power-on
    with no input, with the controller only, or by writing a state into memory (every write is listed). A probe also
    says when a result depends on the emulator. Examples: every transfer from power-on to the title, all 258 rooms
    entered once, the eight boss rooms, a save at an inn and its load, and a random battle with spells cast.
  - **It reads addresses and types from your build** (the ELF, the asset catalogue, the headers), so a probe names
    `gBattleState` rather than a number, and a new question can be asked the same way.
  - **What it needs:** Python's standard library and ares v148, unmodified. ares publishes a Windows binary; on Linux
    you build it from its release's source, and it needs a Vulkan driver (Mesa's software driver is enough).
  - **It is optional.** The build, the modification tests and the byte-identity check never use it.
  - All 18 probes pass on Windows and, from a clean clone, on Debian 13, with the same verdicts. A run in an emulator
    shows what that run did. It does not show what a real console's timing would do, or what happens in places no probe
    visits.
- **A defect of the original that was not known before: spell input opened in the field stays open when a battle
  starts.** Whose turn it is is checked only when the input opens. If a battle begins while it is open and an enemy has
  the first turn, A casts the spell in the enemy's turn. Pressed at once, that enemy's turn never comes; pressed later,
  Brian casts once more than the turns allow. A cast pressed while a killing blow lands keeps him standing at 0 HP until
  the next hit. All three were seen in ares ([docs/BATTLE.md](docs/BATTLE.md), "Turns"; marked `BUG` at `UpdateBrian`,
  `src/game/player.c`).
- **Questions the runs answered:**
  - **The sound player's event queue** holds 32 events. If it ever filled, it would lose the player's own timer event,
    the audio thread would never leave its loop, and the whole game would stop (forced in ares). The highest use seen in
    the completed runs is 12 events, which is not shown to be the game's maximum ([docs/AUDIO.md](docs/AUDIO.md)).
  - **Cutting off a cast.** In Brian's own turn only one enemy spell can do it: Nepty's, which leaves a single frame
    between two of its shots in which he can start casting. He loses the MP, and his turn stays open
    ([docs/BATTLE.md](docs/BATTLE.md)).
  - **Characters left from the last room.** `SetupNPCs` does not clear the list of characters last drawn, so on a room's
    first frame one of them can push Brian as he walks in. At one door this always happens, and he is moved 4 units
    ([docs/VIEW.md](docs/VIEW.md), "For a port"; marked `BUG` in `src/game/enemy.c`).
  - **Effects that travel with a spell.** A spell can outlive its own model. It then goes on writing its position into
    the freed effect slot, so the next effect to take that slot moves along with the spell
    ([docs/EFFECTS.md](docs/EFFECTS.md)).
- **Corrected:**
  - [docs/MEMORY.md](docs/MEMORY.md) said that the game reaches its title after 760 transfers in 90 seconds. That run
    had stopped in the intro. The title comes about 132 seconds after power-on, after about 2,060 transfers, nearly all
    of them sound samples. The page now also lists what its later runs covered and what they did not.
  - [docs/AUDIO.md](docs/AUDIO.md): cursor sounds 7 video frames apart all play; only 6 apart are lost. The audio
    buffers' use, not measured before, is now given for each kind of run.
  - [docs/ROM_MAP.md](docs/ROM_MAP.md) listed as open several things that other pages had settled: which animations the
    monsters never play, whether a sign's text can read past its block (five do, harmlessly), and whether the region
    blocks, the HUD's records and the spells' geometry were decoded (they are typed). It also said the spell and
    cutscene banks might hold code; they hold data. The page now keeps only its two open questions and says where the
    rest is described.
- **Where to find it:** the README, [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and
  [docs/METHODOLOGY.md](docs/METHODOLOGY.md) lead to the kit's page. METHODOLOGY.md also says that a byte match does not
  prove the pages' descriptions of behaviour, and how to check those that were measured.

## Snapshot 19, 2026-12-11: The state of windows, save pages and map models named

Also: corrections from a third independent reading (magic, the world simulation, audio), and the effects' WAVs at the
rate the game plays them.

The ROM still builds byte-identical; the figures for the main image are unchanged. This snapshot changes names,
comments, documentation and the audio tools.

- **If you keep an edited sound effect, save it again once** ([docs/AUDIO.md](docs/AUDIO.md), "Kept edits saved against
  the old header"):
  - The extracted effect WAVs (`assets/audio/samples/sfx/sample_NN.wav`) now record 22,050 Hz in their header instead of
    44,100 Hz. The game plays an effect's sample at the audio output rate, nominally 22,050 Hz, multiplied by the
    sound's pitch; no code reads the sound-effect bank's 44,100 Hz value. A tool or player that used the old header
    therefore played every effect an octave high and twice as fast. Only the header changed: the sample data, the bank's
    records and the ROM are unchanged. The music WAVs already recorded 22,050 Hz.
  - A kept edit of an effect WAV saved before this change still records the old header, so `./configure` stops on it
    once, with the message "the extracted sound is not the one ... replaces", and removes the generated WAV. To keep the
    edit, copy your kept WAV (`asset_patches/audio/samples/sfx/sample_NN.wav`) to
    `assets/audio/samples/sfx/sample_NN.wav` and save it again with
    `python3 tools/asset_patches.py save assets/audio/samples/sfx/sample_NN.wav`. The sample data is the same, so the
    build is the same.
  - `tools/vadpcm.py` now warns when a WAV's header is not 22,050 Hz. An edit of the game's own sample whose header
    still records 44,100 Hz plays correctly, because only the header is wrong; set the header to 22,050 Hz and save the
    edit again to remove the warning. A sound recorded at 44.1 kHz plays at half its speed and pitch, and must be
    resampled to 22,050 Hz.
- **Renamed** (no value, type, offset or size changed). The models these names refer to are drawn at their own angle in
  a translucent render mode, not turned toward the camera as billboards are:
  - `DrawMapBillboards` is now `DrawMapTranslucent`;
  - `gBillboardProps` is now `gTranslucentProps`, `gBillboardCount` is now `gTranslucentCount`, and `gBillboardPtr` is
    now `gTranslucentPtr`;
  - `Message.id` is now `Message.type`, because the field holds the message window's type.
- **Names for values that were raw numbers** (no value, type, offset or size changed):
  - the message windows' flag bits (`MESSAGE_` in `include/quest_types.h`) and the text codes the windows act on
    (`TEXT_` in `include/game/text.h`) ([docs/INTERFACE.md](docs/INTERFACE.md));
  - the save pages' state bits, steps, prompts and progress messages (`SAVE_MENU_`, `SAVE_STEP_`, `SAVE_PROMPT_` and
    `SAVE_MESSAGE_` in `include/game/save_menu.h`) ([docs/SAVE.md](docs/SAVE.md));
  - the map models' flag fields and kinds (`MODEL_` and `MODEL_KIND_` in `include/quest_types.h`)
    ([docs/MAPS.md](docs/MAPS.md));
  - `text/encoding.json` now describes code 0xF2 as a choice box, which the inns use for their Yes / No question, not as
    a save prompt.
- **Newly documented:**
  - when a message window opens, how long it stays open, which window is in front, and when control returns to the
    player ([docs/INTERFACE.md](docs/INTERFACE.md));
  - the save pages' flow from the prompt to the write ([docs/SAVE.md](docs/SAVE.md));
  - the map models' per-frame lists ([docs/MAPS.md](docs/MAPS.md));
  - the battle path's capacities, which modified battles and a port's buffers must respect
    ([docs/BATTLE.md](docs/BATTLE.md));
  - where a text's end, page and question codes take effect ([docs/TEXT.md](docs/TEXT.md)). The message window acts on
    these three codes only at the start of a typing step, right after a character, or right after another of the three.
    Anywhere else, for example right after a new-line code or before the first character of a later page, the window
    passes over the code without acting on it: an end code does not stop the text unless the page is full at that point,
    a page code can make the next page lose a character, and a question code opens no choice box. The original texts
    place every page and question code after a character, so new or edited text must do the same (11 page codes fall at
    the start of a later page and have no effect). Three original texts end after another code: two still stop because
    their page is full there, and the third belongs to an NPC in a room that no play reaches;
  - the hazards, each labelled with what is known to reach it ([docs/PORTING.md](docs/PORTING.md)).
- **Defects of the original, now marked `BUG` in the source where they happen,** each with what is known to reach it
  ([docs/PORTING.md](docs/PORTING.md)):
  - `FindMapObjectInFront` wraps the difference between Brian's yaw and an object's use direction by pi instead of 2 pi.
    For 72 of the 88 chests and map objects, Brian can also use the object while facing 135 to 180 degrees away from
    that direction, and objects whose use direction is near +-pi refuse part of their intended window (computed over the
    records, not run; `src/game/map_objects.c`, [docs/MAPS.md](docs/MAPS.md));
  - `LoadMap` records any arrival in map 6 as the Return point. A Return cast after Brian leaves map 6 through a dungeon
    therefore sets him down at the last arrival's coordinates, which can be outside the town and off the floor
    (`src/game/map.c`, [docs/GAME_FLOW.md](docs/GAME_FLOW.md));
  - floating models drift when Brian moves between rooms of the same map. The game sways each floating model around a
    rest position. Every `LoadMap` clears the rest positions, and the next `SortMapModels` saves each floating model's
    current position as its new rest position. A change of room inside the same map does not reload the map's model
    records, so that current position still includes the sway from the last visit, and the model moves a little further
    with every such change. In ares, map 12's floating models moved by the same step, about (+21.8, +0.3, -21.8), on
    every round trip. Loading another map reloads the records and restores the original positions (`src/game/map.c`,
    [docs/MAPS.md](docs/MAPS.md));
  - when Brian arrives through a kind-3 door, `SpawnBrian` passes `StartDoorAnimation` a local variable it never set.
    The value is a stack word that names no model, so that door's gate never moves (`src/game/player.c`,
    [docs/MOVEMENT.md](docs/MOVEMENT.md));
  - `InitDayPalette` clears the play time's tick counter at every field start, so the partial minute of play in each
    room is lost (`src/game/lighting.c`, [docs/VIEW.md](docs/VIEW.md));
  - a sound requested again while a stop of the same sound is still pending is never played. In ares, cursor sounds
    requested six retraces apart are silent every other time (`src/game/audio.c`, [docs/AUDIO.md](docs/AUDIO.md));
  - latent: if the first call of `FadeMapPalette` requested palette 1, it would read through a NULL palette pointer
    before it reached a division by zero. Every identified path to that first call requests palette 0, and no shipped
    path is known to reach the palette-1 case (`src/game/map.c`, [docs/VIEW.md](docs/VIEW.md)).
- **Behaviour a reimplementation has to keep, now documented:**
  - the encounter roll and the MP and agility counters count the step Brian asks for before the wall test, so walking
    into a wall advances them ([docs/BATTLE.md](docs/BATTLE.md), [docs/MAPS.md](docs/MAPS.md));
  - an enemy's turn ends when it casts, so Brian's turn runs while the enemy's spell is still in flight
    ([docs/BATTLE.md](docs/BATTLE.md));
  - the projectile pool's users besides spells, the pointers its holders keep into it, its limits, and what a spell
    spawns at each of its four stages ([docs/EFFECTS.md](docs/EFFECTS.md));
  - the four rules by which `LoadMap` sets the Return and Exit points ([docs/GAME_FLOW.md](docs/GAME_FLOW.md));
  - three lists that the game logic depends on are filled by drawing code, not by the logic: the NPCs within 300 units
    of Brian (`gNpcsDrawnList`, filled by `DrawNPCs`), the enemies drawn (`gDrawnEnemies`, filled by `DrawEnemies`), and
    the props on the map tiles around the camera (`gPropsNear`, filled by `SortMapModels`). The next frame's logic uses
    them: talking and the camera's lift over NPCs read the NPC list, and the collision push-outs between Brian and NPCs,
    enemies and props read all three. A port that runs the game logic without drawing, or at another rate, must still
    fill these lists before each logic frame ([docs/VIEW.md](docs/VIEW.md), [docs/MOVEMENT.md](docs/MOVEMENT.md));
  - which NPCs are in a room depends only on the submap, and NPCs keep walking while a message window is open
    ([docs/NPCS.md](docs/NPCS.md));
  - music and sound effects share the audio library's 16 voices. When every voice is busy and a note or a sound needs
    one, the library takes the voice with the lowest priority. A music note drops to the lowest priority when it is
    released, so the library first takes notes that are fading out, which cuts their fade-out short. Some shipped songs
    need more than 16 voices at their peaks when those fade-outs are counted, so this happens with no sound effect
    playing: in ares, map 29's song took a voice this way. While sound effects are playing, a held note or a sound can
    be taken instead. A port that mixes with more voices, or chooses voices another way, sounds different at these
    moments ([docs/AUDIO.md](docs/AUDIO.md), [docs/PORTING.md](docs/PORTING.md));
  - each track of a song loops at its own period, so the tracks of four songs drift out of step over time;
    `gMusicPlaying` records the last change of music that took effect (a song, or -1 for silence); a song's own end and
    a fade-out leave it unchanged, so a new request for a song that has ended or faded out is ignored; which thread
    calls the sound player, and which audio calls a multithreaded port must serialise ([docs/AUDIO.md](docs/AUDIO.md)).
- **For a port: the FPU traps invalid operations** ([docs/PLATFORM.md](docs/PLATFORM.md),
  [docs/MOVEMENT.md](docs/MOVEMENT.md)). `osInitialize` sets the FPU's control register to flush denormals and to enable
  the invalid-operation exception, and every thread gets the same setting, so an invalid operation stops the thread that
  makes it. The game relies on making none, but the wall push can: a mover exactly on certain vertices of a slanted wall
  divides by zero, and the main thread stops (measured on the original ROM). A host with the exception masked continues
  with NaN instead.
- **Corrected:**
  - the reset fade lasts 29 retraces at every music setting but the lowest, and a finished fade-out can leave the
    stopped music player at a volume of 1 to 27, which the reset fade never ends (`src/game/audio.c`,
    [docs/AUDIO.md](docs/AUDIO.md));
  - the audio heap's DMA buffers are 31 buffers of 0x500 bytes ([docs/MEMORY.md](docs/MEMORY.md));
  - `gPropsNear` holds the props of the tiles around the camera's eye, not the props near Brian (`include/game/map.h`);
  - [docs/EFFECTS.md](docs/EFFECTS.md) referred to a description of the spells' particles that did not exist; it now
    describes what a spell spawns;
  - the time of day's comment no longer lists a freeze that nothing sets (`include/game/lighting.h`);
  - the statements about wall traps now cover only what was checked: the 722 fixed places, the new game's spawn and the
    ending's NPC records lie on no trapping vertex, and whether normal play can reach a trap is neither shown nor ruled
    out ([docs/MOVEMENT.md](docs/MOVEMENT.md), [docs/PORTING.md](docs/PORTING.md));
  - seven encounter zones, not nine, hold seven packs ([docs/BATTLE.md](docs/BATTLE.md));
  - the save list's place name also depends on the room in maps 15, 16, 18 and 22, and entries 17 and 18 of the
    place-name table are NULL ([docs/PORTING.md](docs/PORTING.md)).
- **Docs:** ARCHITECTURE, AUDIO, BATTLE, CATALOGUE, DECLARATIONS, EFFECTS, GAME_FLOW, INTERFACE, MAPS, MEMORY, MOVEMENT,
  NPCS, PLATFORM, PORTING, SAVE, TEXT and VIEW.

## Snapshot 18, 2026-12-09: Corrections from a second independent reading

The animation key's axes, the boss camera table's whole extent, the game state that the frame's drawing changes, the
story's keys and the measured frame rates.

The ROM still builds byte-identical; the figures for the main image are unchanged. A catalogue fix, a type's member
names, docs and comments.

- **The record catalogue** counts a root table by every bound and checks each table's size against the build's own
  symbol. The record of `gBossCameraSetups[8][2]` now covers its whole 0x1C0 bytes; the first bound alone had halved it.
  `tools/test_record_catalogue.py` injects that error too: 25 faults, 25 caught
  ([docs/CATALOGUE.md](docs/CATALOGUE.md)).
- **`ModelKeyFrame`'s angles are named by their axes:** `yrot`, `xrot` and `zrot`, the rotations about y, x and z in
  that order, as `ModelKey` names them. No value, type, offset or size changed; the typed animation and camera-path
  sources follow at `./configure` (`include/quest_types.h`, [docs/NPCS.md](docs/NPCS.md)).
- **What the frame's drawing does to the game** ([docs/VIEW.md](docs/VIEW.md), [docs/INTERFACE.md](docs/INTERFACE.md)).
  A port that draws apart from its logic must move these into its tick:
  - `DrawDialogueBox` closes a message window, counts `gMessageWindowsOpen` down and takes a choice box's answer; a
    boss's battle, every return of control after a message and the ending's page timer wait for that count;
  - `ItemMenu` uses the chosen item;
  - `SpiritGainWindow` adds the chosen spirit and ends its window.
- **The story's progress** ([docs/GAME_FLOW.md](docs/GAME_FLOW.md), [docs/MOVEMENT.md](docs/MOVEMENT.md)):
  - the story flags have three readers;
  - 19 of the 538 doors test a key item, each door in a table: items 20 to 23 are bosses' drops, items 24 and 25 two
    NPCs' gifts;
  - the way opens to whoever holds the item, whatever its boss's flag says.
- **The end sequence** ([docs/GAME_FLOW.md](docs/GAME_FLOW.md), [docs/PRESENTATION.md](docs/PRESENTATION.md)):
  - the letterbox's two bars;
  - the implicit hand-offs that a way into the ending other than the last boss's defeat must set up;
  - the 2D scene player's hold count belongs to the slot, so the epilogue's last hidden hold lasts one frame. A
    simulation of the scene player ends the epilogue on frame 3,571, the count measured on the original ROM;
  - the staff credits' countdowns (49 frames, 334 in the last scene), the fade's 31 steps, and the music fade, 143 to
    301 retraces by the music setting.
- **Measured in ares on the original ROM**, and kept apart from inference ([docs/VIEW.md](docs/VIEW.md)):
  - the field and the staff credits build a frame every two retraces (30 a second);
  - the Start menu and the epilogue build one every retrace (60 a second), so the epilogue's 3,571 frames take about 60
    seconds;
  - these are the emulator's rates, not a console's;
  - song 20 loops forever, its six tracks over the same 107,520 ticks, about 206 seconds
    ([docs/AUDIO.md](docs/AUDIO.md));
  - Start during a spirit window keeps the window's bit ([docs/GAME_FLOW.md](docs/GAME_FLOW.md)).
- **For a port** ([docs/PORTING.md](docs/PORTING.md)):
  - the main thread waits on the audio thread when the save pages close and at the staff credits' end;
  - before the threads start, the Controller Pak manager takes its frames from the scheduler's retrace queue;
  - `osPfsInitPak` checks the Pak's file system;
  - two of the boss scenes' texts are copied past the resident bank;
  - the logic's rate in each mode.
- **Smaller corrections:**
  - the cleared flag marks a finished game seen since power-on, and only the save writer reads it
    (`include/game/main.h`, `include/game/save_format.h`, [docs/GAME_FLOW.md](docs/GAME_FLOW.md));
  - a new game clears only `gStoryFlags[0]`, the bosses' bits; the staff credits set the sound effects' volume scale to
    0 ([docs/GAME_FLOW.md](docs/GAME_FLOW.md));
  - bosses are numbered by their placement row, and a boss battle's intro draws no random numbers
    ([docs/BATTLE.md](docs/BATTLE.md));
  - L reaches two scenes of the staff credits ([docs/VIEW.md](docs/VIEW.md));
  - the second camera setup of each boss's pair is never read (`include/game/boss_tables.h`);
  - the Controller Pak module turns the screen on to show its menu ([docs/PLATFORM.md](docs/PLATFORM.md));
  - the Pak manager has one function in assembly ([docs/ROM_MAP.md](docs/ROM_MAP.md)), and the epilogue three
    (`include/epilogue_data.h`);
  - the staff credits' data is what the Map page's buffer holds after them ([docs/INTERFACE.md](docs/INTERFACE.md)).
- **Docs:** AUDIO, BATTLE, CATALOGUE, GAME_FLOW, INTERFACE, MOVEMENT, NPCS, PLATFORM, PORTING, PRESENTATION, ROM_MAP and
  VIEW.

## Snapshot 17, 2026-12-08: Corrections from reading this repository as an independent developer would

Also: the frame's random draws, the inventory's limits and the other behaviour that this reading had to reconstruct.

The ROM still builds byte-identical; the figures for the main image are unchanged. Docs and comments only.

- **Twelve statements corrected.** Each was checked against the code, and against the ROM where an earlier claim of fact
  is reversed:
  - The stick never closes a message window: `IsStickHeld` needs `gControllerConnected`, which is only ever 0
    ([docs/INTERFACE.md](docs/INTERFACE.md), [docs/PRESENTATION.md](docs/PRESENTATION.md)).
  - A page waits for A or Z (`text/encoding.json`).
  - The encounter chance is also reset at every room load, by `InitEncounters` ([docs/BATTLE.md](docs/BATTLE.md)).
  - `StartSound` plays a sound only when it is stopped ([docs/AUDIO.md](docs/AUDIO.md)).
  - gameplay_common loads only when `gCurrentMap` is -1 ([docs/MAPS.md](docs/MAPS.md),
    [docs/MEMORY.md](docs/MEMORY.md)).
  - After a load, Brian returns to the save record's own room; after a defeat, to the room of the last inn rest
    ([docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).
  - The boot entry clears main's `.bss` from `gBootStack`, and `main_tail` runs at 0x8006F950, not at its ELF address.
    The start-up loads go on past the resident bank ([docs/MEMORY.md](docs/MEMORY.md)).
  - The NPC files load to `gNpcFileBuffer` ([docs/ROM_MAP.md](docs/ROM_MAP.md)).
  - The intro scans the Controller Pak through `ScanControllerPak` ([docs/PLATFORM.md](docs/PLATFORM.md)).
  - The sky record's field is named in `include/quest_types.h`, and the spell bank's link assertion now says what loads
    at 0x80100000.
- **A full inventory is never reached in the game as shipped.** [docs/PORTING.md](docs/PORTING.md) said so, and now it
  says why. Brian can hold at most 142 items at once, counting every source as if all were taken in the best order and
  none used ([docs/INTERFACE.md](docs/INTERFACE.md)).
- **The battle's random generator and the frame's drawing** ([docs/BATTLE.md](docs/BATTLE.md),
  [docs/PORTING.md](docs/PORTING.md)):
  - The generator has 48 call sites, all direct calls in main. 8 of them are in the frame's drawing, and 6 of those are
    reachable with the original's maps.
  - How many numbers the drawing takes depends on the camera, the active effects and spirits, and the matrices the frame
    took before the glows. Every later draw depends on it, a battle's included.
  - A port that culls, interpolates or adds frames therefore changes later battles.
- **The inventory's limits and the NPC gift** ([docs/INTERFACE.md](docs/INTERFACE.md),
  [docs/ADDING_CONTENT.md](docs/ADDING_CONTENT.md)):
  - A pickup needs a free last slot, and a drop is refused at 3 of an item or 141 items.
  - A gift checks only that Brian holds none of its item. At a full inventory, its item would go to the 151st byte,
    which only the item bar's right arrow reads, and the gift would repeat.
- **For a port** ([docs/PORTING.md](docs/PORTING.md)):
  - The map file is written at each room load and kept across a map's rooms.
  - Two hazards: `ReadController(-1)` with no controller, and `AllocateSaveNote`'s `u8` return.
- **Limits and a data finding:**
  - A battle's six enemies are unchecked ([docs/BATTLE.md](docs/BATTLE.md)).
  - The inn in map 23 room 19 has no respawn row, so its saves load at entrance 0, just inside the door
    ([docs/SAVE.md](docs/SAVE.md)).
- **Docs:** ADDING_CONTENT, ARCHITECTURE, AUDIO, BATTLE, INTERFACE, MAPS, MEMORY, PLATFORM, PORTING, PRESENTATION,
  ROM_MAP and SAVE.

## Snapshot 16, 2026-12-08: An addition across the systems, with its recipe

Also: the bounds it meets, named once; the content the game never uses, settled; map 25's rooms, corrected by play.

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **Adding across the systems** ([docs/ADDING_CONTENT.md](docs/ADDING_CONTENT.md), new). One addition, built from this
  source in a modified build and played: an NPC in the room where a new game starts, with new lines, who gives a new
  item of the healing type with its own record, name, description and icon.
  - The page states what links each system to the next: the item id, the gift, the model's file and the name check's
    scope, the list's order, the strings, the names, the icon, the save, the .bss order and main's addresses. It gives
    the limit each one sets.
  - Its recipe rebuilds the changed ROM from a clean clone given only the kept asset changes and the tracked files'
    diff. The page says what the builds checked and what was seen in play.
  - Item 25, which the original gives no record, gets one first. An all-zero record keeps it unusable, as the bytes the
    original reads there do.
- **The bounds an addition meets, each stated once:**
  - `SPEAKER_NAME_SIZE` sizes `gSpeakerName` and `Message.name` and every copy into or out of the speaker name
    (`StartNPCText`, `StartNPCTextFromRAM`, `LoadSignText`, the boss scenes, `OpenMessageWindow`, `ResetMessageWindow`).
    `text/encoding.json`'s name limits name it, and `tools/text_build.py` stops when a limit differs from its C
    constant.
  - `NPC_MAX` sizes `gNpcs` and `gNpcsDrawnList`; `SpawnNPCs` counts nothing.
  - `ITEM_COUNT` and `ITEM_RECORD_COUNT` count the item ids and the records, and the generated item tables check their
    rows against them as they build.
  - The boss scenes' names and texts are checked against the copies the code makes of them, and the text steps depend on
    the header that holds the constants they check.
- **The content the game never uses**, settled from the whole program: every statement that sets the state (the
  animation set, the song requested), every value it takes and every reader of the NPC files, enumerated in the C; in
  the machine code, every call of each writer is one of those call sites, and no pointer to one exists. The code kept as
  assembly sets none of it.
  - **The animations no code plays** ([docs/BATTLE.md](docs/BATTLE.md)):
    - **Never set:** 149 of the 440 animations of the 67 monster models, and Beigis' entries 7 and 8. 124 of the 149
      name a part table a played entry of the same set uses, so only 25 hold keyframes the game never plays.
    - **Set but never shown:** set 2's model 1's entries 5 and 6. This is an inference from the timing: no run shows it.
    - **Still open:** in 12 models, 19 entries after the last one set are animations by the table's structure alone. The
      build keeps them raw.
  - **The songs nothing requests** ([docs/AUDIO.md](docs/AUDIO.md), `include/game/sound_ids.h`): songs 4, 16, 17, 28,
    29, 32 and 40. Each holds the same bytes as the song at its index in Quest 64's US release.
  - **The NPC content no record reaches** ([docs/NPCS.md](docs/NPCS.md)) is never shown or played: five models, three
    animations, two held meshes, four names and 41 lone end commands, and 182 entries of the reached models that the
    code never plays. Area 5's two unused names (the Red and White Rose Knights') are read but never drawn: the copies
    of the two names before them run into them.
  - **The asset catalogue** (`tools/asset_undrawn.tsv`, [docs/CATALOGUE.md](docs/CATALOGUE.md)): 40 of the 74 assets
    nothing is known to draw are now shown never drawn. Only that content loads them.
- **Never used is not removable.** All of it stays in the build at its original place, and a modified build or a port
  that leaves some of it out keeps what depends on that place:
  - The animations and the songs are addressed by index (a model's table entry, a song's row in the sequence bank's
    table). Removing one renumbers everything after it, so a build that drops one keeps its slot.
  - What follows a removed piece of an NPC file moves. In a build from this source every reference follows by name; a
    patch of the original ROM must move every later address itself.
  - Area 5's two unused names are the last strings of its file, and the copies before them read into them. Removing or
    shortening them can leave those copies reading past the file's end: harmless on the console, while a port that gives
    the file a buffer of its exact size must allow the read or copy by length.
- **Map 25's rooms, corrected by play:** its rooms 0 and 1 are Colleen's Cottage, not the Pirate Ship the source's
  comments called them. Its later rooms are the ship's: interiors entered from the Isle of Skye (the innkeeper in room
  3), cabins entered from three ports, and two rooms entered from the World of Mammon. Corrected in `eltail.jp.yaml`
  (map 25, and map 12's doors into it), `include/maps.h`, the spirit table and the map table.
- **CREDITS.md:** three entries no longer cite a file outside this repository.
- **Docs:** ADDING_CONTENT (new), AUDIO, BATTLE, CATALOGUE, INTERFACE (item 25's record can be added), NPCS and TEXT.

## Snapshot 15, 2026-12-06: Equivalent C for the seven functions kept as assembly

In a non-matching configuration. Also: the shared blocks' collision meshes typed, and the spell bank's unreached bytes
described.

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The non-matching configuration** ([docs/PORTING.md](docs/PORTING.md#the-non-matching-configuration)).
  - `./configure --non-matching` builds the game with C in place of the seven functions the original build keeps as
    assembly: the epilogue's frame, scene player and scrolling backdrop, the intro's scene player and its two Controller
    Pak questions, and the Controller Pak manager's entry. Each function's equivalent C sits beside its `GLOBAL_ASM`
    line, under `#ifdef NON_MATCHING`. Its ROM is not the original's; the build writes its boot checksum. Plain
    `./configure` builds the original ROM byte for byte, as before, and the seven count as assembly in every figure.
  - None of the seven has an honest matching form. Each needs a construct that only steers IDO's register allocation or
    stack frame (a dead sum, an empty block, an unused frame-filling array), or a file layout this source does not have.
    Each function's source comment gives its reason.
  - Their code against the original's: the epilogue's frame is the original's instructions; the two scene players have
    the original's count with registers given out differently; the backdrop is 817 instructions where the original has
    815; the two questions are two instructions shorter each (a smaller frame); the Controller Pak manager's entry is
    the original's but for one store placed in a call's delay slot.
  - The storage is the original's: what the original's functions keep as statics are statics again, and the four files'
    .data and .rodata are the original's byte for byte. The epilogue's data keeps its addresses; the intro overlay's
    lies a little lower.
  - How it was checked: a non-matching ROM differs from the original only in the four files (every other input section's
    bytes unchanged, or a word relocated to its moved target). In an emulator the two builds ran the same paths and
    compared equal at every checkpoint (screenshots, state, display lists): the Controller Pak manager's seven
    scenarios, the intro to the title and with START pressed, both Controller Pak questions with each answer, the
    epilogue from the last boss's defeat to its end, and the backdrop under forced state. In the backdrop's run one band
    of strips takes its texels from the address its out-of-range table entries give, and it varies from run to run in
    either build. Not reached at run time: the manager's returns of 0 (no controller, no pak, another accessory, other
    errors), two of `osPfsNumFiles`'s error results, a delete that succeeds or returns 1, and a repair that succeeds;
    the intro's music fade-out and a scene with no free slot; the questions' other inputs; the backdrop's reset (a call
    with 0 as its first argument, which the game never makes) and its scroll leaving the 32-bit range.
- **The epilogue's data is its code file's**: the list, its spawned flag, the frame's display-list index and the
  backdrop's seven statics (0x30 bytes), then the generated tables. The intro's 2D scene state is named as the
  epilogue's. The scene engine's flags are signed, and the epilogue's next sprite and anchor unsigned, as the code uses
  them.
- **Found about the game** ([docs/PRESENTATION.md](docs/PRESENTATION.md), [docs/PORTING.md](docs/PORTING.md)).
  - The epilogue's backdrop never runs: the scene ends at its frame 3,571, before the backdrop's first call at 3,960.
    Called, it would read its one-entry table at entries 1 and 2, which are the painting palette's colours, and the
    width they give would scroll it out of the 32-bit range by the scene's frame 4,829.
  - The intro's music fade-out at its scene's frame 7,680 is never reached: the scene ends at 7,511.
  - Each Controller Pak question reads its last stick direction before writing it, on its first frame, from .bss the
    overlay's loader does not clear.
- **The shared blocks' collision meshes** ([docs/MAPS.md](docs/MAPS.md)): the first piece of gameplay_common,
  interiors_common and every region block, and two of field_shared's records, are chains of the game's collision format
  (174 meshes, 787 faces). They are now typed records with names. No reference reaches them, and a read watch over them
  during play in six maps saw no read.
- **The spell bank's unreached bytes** ([docs/EFFECTS.md](docs/EFFECTS.md), [docs/ASSETS.md](docs/ASSETS.md)): 1,933
  bytes no reader reaches: padding, an effect model no table names (its texels, quad, list and render-mode list), a mesh
  of six quads and end-command words. Its three display lists that no table names, and the vertex rows two of them load,
  are raw records whose vertex loads' address words are names, so they follow a change of layout. The glow texels stay
  raw.
- **Names:** no function renamed or removed. Nine of the intro's placeholder data names are now named scene state
  (`gIntroSceneFrame`, `gIntroCueLists` and seven more); 14 raw pieces' names gave way to the typed records' own; 364
  data names and one type (`EpilogueBackdropPicture`) are new.
- **Docs:** ARCHITECTURE, ASSETS, AUDIO, EFFECTS, MAPS, METHODOLOGY, PORTING, PRESENTATION and SAVE.

## Snapshot 14, 2026-12-04: How the original stored its graphics

Also: how its lists use a texture's alpha, the signs checked by the build, and the bytes a drawn window reads that no
image holds.

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **How the original stored its graphics** ([docs/ASSETS.md](docs/ASSETS.md), "How the original stored its graphics").
  - 4,516 8-aligned words in the original ROM equal `gsSPEndDisplayList()`. 3,964 of them end display lists. The other
    552 are end-command words stored between two items, after an item's zero bytes up to the next 8-byte boundary. The
    doc gives the count per block and family, the exceptions and the searches.
  - What the bytes show is kept apart from how they were made. The words' place and value are what the bytes show. That
    the developer's asset converter ended each group of stored items with one is the likeliest reading, but it is
    inferred, not settled: no tool or source file of the developer is known.
  - No list, code site or pointer word the searches cover reaches one, so the words are unreferenced by those searches.
    The only loads that cover any are the menu sheet's stub views, which no code draws, and one projectile material's
    texture. Both read the words as texels.
  - Quest 64's ROM has the words in the same places: of 560 runs of images both ROMs hold, 557 are followed the same way
    at their counterpart.
  - Comments that called these words "the asset tool's" now call them end-command words: 279 in `eltail.jp.yaml`, and
    those in `docs/ARCHITECTURE.md`, `docs/INTERFACE.md` and `docs/MAPS.md`.
  - **Stored items nothing reads** ([docs/MAPS.md](docs/MAPS.md)): a 256-colour palette no list loads before 24 of the
    26 CI8 map textures (probably the one each texture was converted with), and three 32 x 32 RGBA16 images in the maps
    that no list loads. Both are unreferenced by the searches the doc names.
- **How a list's draws use a texture's alpha** ([docs/CATALOGUE.md](docs/CATALOGUE.md), "`alpha`: how a list's draws use
  a texture's alpha").
  - For each of the 7,584 texture loads in display lists, the catalogue now records how the draws after it use the
    texture's alpha, read from the render state the list sets (`alpha`, with `render_modes` and `combiners`).
  - 284 are cut out by coverage, 64 are translucent and 49 are drawn elsewhere. The rest use opaque modes whose alpha
    compare the caller sets.
  - The world's lists draw after `BuildFrame` turns alpha compare off, so for them an opaque mode left to the caller
    ignores the alpha.
  - A case the rule cannot settle is `undecided`; none occurs in the original.
- **The bytes a drawn window reads that no image holds** ([docs/CATALOGUE.md](docs/CATALOGUE.md)).
  - A drawn window that reads such bytes now gives their spans with their hashes (`unheld`), so a tool can check them as
    it checks an image's bytes.
  - There are 12 such windows: the window frame's edge, a projectile material's texture and ten menu-sheet entries.
- **The signs, checked by the build** ([docs/MAPS.md](docs/MAPS.md), "Rows in main's map tables").
  - `tools/check_signs.py` runs after the link and before the ROM is written.
  - It stops the build when a sign's name or text would end past the bytes `LoadSignText` copies (0x20 and 0x200), when
    a sign's offset is not the start of a string, or when a room has more signs than the 16 slots of `gRoomSigns`, which
    `LoadRoomSigns` fills with no bound.
  - These are prevented in builds from source; a patched ROM can still hold them. The fullest room has 9 signs.
- **The catalogue's other changes:**
  - The Controller Pak menu's sprites are records: 57 layouts.
  - A table entry drawn at a size now counts as a load that checks its definition, so "typed definitions no load checks"
    went from 574 to 401.
  - Two constraints are now accepted: a projectile texture drawn both as I8 and as CI8, and the Controller Pak menu's up
    arrow, drawn 16 x 22 from a 16 x 15 image.
  - The catalogue holds 3,487 assets and 9,978 references, with 0 problems.
- **Two facts settled:**
  - Item icon slots 26 to 31 are demonstrably unused by the game's own data: every item id it gives is 0 to 25. An item
    id of 32 or more would read past the icon block ([docs/INTERFACE.md](docs/INTERFACE.md)).
  - The audio microcode's text ends at 0x4E8A0, at its last instruction and that instruction's delay slot. Zeros follow
    up to the RSP's 8-byte DMA unit (`eltail.jp.yaml`).
- **Names:** no function, type, constant or data name was renamed or removed.
- **Docs:** ASSETS, ARCHITECTURE, CATALOGUE, INTERFACE and MAPS.

## Snapshot 13, 2026-12-04: Textures typed where their own loads settle them

Also: unused meshes as raw records, and the catalogue's references to textures chosen at run time.

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The NPC files' textures that only unplayed lists load** ([docs/NPCS.md](docs/NPCS.md)). 40 textures were raw pieces:
  - 38 are loaded only by the lists of animations the code never plays;
  - 2, in the held objects, only by meshes no table names.

  Each one's loads agree on one RGBA16 shape whose bytes are the piece, so each is now an image of that shape, named by
  its file's texture numbering. `tools/asset_undrawn.tsv` lists them: nothing the game plays draws them.
- **The shared blocks' unused meshes as raw records** ([docs/MAPS.md](docs/MAPS.md)).
  - 19 meshes no table names were raw pieces in gameplay_common, interiors_common, field_shared and three region blocks.
    Each is a vertex run, then the display list after it that loads exactly those rows.
  - Each is now a records unit of a `RawVtx` and a `RawGfx` record, named `<block>Orphan<offset>Vtx` and `DL`. Their
    texture and vertex addresses are names, so a mesh follows a change before it.
  - The three textures only these meshes load are images: gameplay_common +0x13B0, 32x32; region_0 +0x36B0 and region_4
    +0x3480, 32x64; all RGBA16.
- **The evidence is static.** The unused content above is shown unused by its structure and the code's paths. None of it
  was seen in play.
- **The catalogue's references to textures chosen at run time** ([docs/CATALOGUE.md](docs/CATALOGUE.md), "A parallel
  table" and "A record's selected texture").
  - The window frame's two tables (`D_800616D0`, `D_800616E4`) join the parallel tables. The frame's 1x1 edge
    (`D_80061DE8`) is drawn from its first byte, and its 16 stored bytes stay raw.
  - `SELECTED_TEXTURES` gives the shape the code draws a record's texture at, from the record's own fields: the
    projectile materials (`gProjModelDefs`) and seven dust templates. Material 33's texture, a raw piece, is a reference
    starting in no asset.
  - A check holds that some record draws each asset in its own type: materials 12 and 32 draw the same texture as I8 and
    as CI8.
  - The catalogue holds 3,487 assets, 74 of them nothing is known to draw, and 56 record layouts.
- **Names:** no function, type or constant was renamed or removed. The 58 data names of the retyped pieces were replaced
  at their addresses:
  - the 40 textures' `g<File>Raw_<offset>` by `g<File>Tex_<number>` (for example `gNpcHeldRaw_0E90` → `gNpcHeldTex_09`);
  - the three world textures' by `Tex_<offset>` names (`gGameplayCommonRaw_013B0` → `gGameplayCommonTex_013B0`, with the
    0x1800 bytes after it `gGameplayCommonRaw_01BB0`; `gRegion0Raw_036B0` → `gRegion0Tex_036B0`; `gRegion4Raw_03480` →
    `gRegion4Tex_03480`);
  - the 15 pieces that held the meshes by each mesh's two records (for example `gGameplayCommonRaw_0B980` →
    `gGameplayCommonOrphan0B9E0Vtx` and `gGameplayCommonOrphan0B9E0DL`).
- **Docs:** CATALOGUE, INTERFACE, MAPS and NPCS.

## Snapshot 12, 2026-12-03: The music and sound samples as source

Also: the main image's game data in C, and the catalogue's variable records.

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The music and sound-effect samples as source** ([docs/AUDIO.md](docs/AUDIO.md), "The samples"). `./configure` writes
  each of the 75 samples (47 for the music, 28 for the sound effects) as a WAV file, 16-bit PCM decoded from your ROM
  (`assets/audio/samples/`). The build encodes each back to VADPCM with the codebook of the wavetables that play it, and
  all 75 come out byte-identical. The two sample tables are generated in the original order, with its alignment, padding
  and tails (`tools/splat_ext/samplebank.py`). The banks' wavetables name each sample's label and length, so a sample
  that changes size moves the ones after it and every wavetable follows. A sample changed in place or added is kept by
  `tools/asset_patches.py`; `tools/vadpcm.py` designs its codebook and loop state. The codec is ZeldaRET's VADPCM code
  (CC0-1.0, unmodified; `tools/vadpcm/PROVENANCE.md`), which `./configure` builds with your C compiler.
- **The main image's game data in C.** The game tables the main image still held as binary pieces are C in the units
  whose code reads them:
  - the save prompt's choices, the enemies' action handlers and the element masks;
  - the bosses' HP and MP bonuses;
  - the spells' handler tables and motion tables, the element order, and the status and accuracy tables;
  - the battle camera's per-map adjustments and the bosses' arena radii;
  - the screen fade's quad, display lists and ramps;
  - the game state.

  Each table's count is stated once, and the loops over it follow (`ARRAY_COUNT`, or a named count such as `MAP_COUNT`,
  `BOSS_COUNT`, `STATUS_SLOT_COUNT` or `MAP_BGM_ROWS`). BATTLE.md, MAPS.md and AUDIO.md give the limits a row added to
  these tables meets. `tools/check_main_data.py` checks after a build that no name resolves into a binary piece of the
  main image but the listed ones of the RSP microcode, the SDK and the interface. `tools/check_decls.py` checks that a
  table defined without a length has the rows its declaration counts.
- **The catalogue's variable records** ([docs/CATALOGUE.md](docs/CATALOGUE.md), `symbols`). An array of arrays is sized
  by all of its bounds: 14 records gave too small a size. The element types of the main image's arrays declared without
  a length are laid out, so their records have counts again (`gSigns`: 38). Two checks guard them: a size that differs
  from the build's own, and an array declared without a length whose element type is not laid out.
- **Names:** no function was renamed, and no type, constant or macro was removed from the headers; four counts were
  added (`MAP_COUNT`, `BOSS_COUNT`, `STATUS_SLOT_COUNT`, `MAP_BGM_ROWS`). The tables' names are the same, now defined in
  C, but for the screen fade's: `D_8004F4D0` → `gScreenFadeQuad`; `D_8004F5B4` → `&gFadeRampBlack16[5]`, where the HUD's
  fade starts; `D_8004F5DC`, `D_8004F61C`, `D_8004F69C` and `D_8004F73C`, addresses inside the ramps, are gone.
  `gBossBattleRadii` now names the first radius (0x8004F2A0), one word after the address the code forms: it reads
  `gBossBattleRadii[gBattleBoss - 1]`. Two English battle texts no code reads are named `gBattleEscapedTextUnused` and
  `gBattleWonTextUnused`.
- **Docs:** ARCHITECTURE, ASSETS, AUDIO, BATTLE, CATALOGUE, DECLARATIONS, GAME_FLOW, INTERFACE, MAPS, METHODOLOGY,
  PORTING and VIEW.

## Snapshot 11, 2026-12-01: The game's memory, and more of its data in C

The Controller Pak manager's data in C, the effects' art, what is in RAM and when, and the catalogue's records.

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The Controller Pak manager's data and state in C.** Its 20,656 bytes of data are typed in its code's own unit, as
  the original compiled them: 37 images and 17 palettes as PNG-backed arrays, its five sprite lists (334 records), its
  six messages as source text, its frame count, buffers and font metrics. Its state (0x280 bytes of .bss) is C too.
  `PakMenu_DrawText` is C, adapted from earlier work (CREDITS.md): 15 of the manager's 16 functions are C. Its entry and
  the intro's two Controller Pak questions stay assembly, each with the barrier found described at its `GLOBAL_ASM`
  line.
- **PNG-backed arrays** (`tools/png_arrays.py`): a records unit its C file includes can hold images and palettes as
  arrays whose bytes come from PNGs when you build, kept across rebuilds by `tools/asset_patches.py`: CI, I8 and RGBA16
  pictures, `u64` arrays and rows of frames. A records unit can stand in the middle of a C file's data
  (`tools/splat_ext/cdata.py` marks where the file's own data resumes).
- **No game C unit reads your ROM by offset any more.** The flames' palettes and frames, the map dust's and the second
  dust's art and the spirit sparkle's frames are PNG-backed arrays (`assets/effects/`); the opening speech is source
  text (`assets/opening_speech.strings.txt`), with a link check that it fits the bytes its reader copies; the bosses'
  names are typed bytes, each with the name it reads.
- **The effects** ([docs/EFFECTS.md](docs/EFFECTS.md)): how the game makes, keeps and draws them: the particle pool, the
  effects with slots of their own and what each does when full, the map's effect props and their frame selection, their
  art, and what an edit can change.
- **The game's memory** ([docs/MEMORY.md](docs/MEMORY.md)): the RAM layout as one definition, `tools/memory_layout.tsv`:
  every region's start, bound, occupants, names, modes and loader. The managed regions' link addresses come from it, and
  the build checks the link against it. The resident bank is typed whole: the HUD's records, lists and art, the bosses'
  data and texts, every pointer a symbol; the four runs nothing references stay raw, each with its identity.
- **The catalogue's records.** The asset catalogue now also holds what a tool needs to read the game's data in the ROM a
  build wrote:
  - the record types' layouts, generated from the headers and checked by the compiler before every catalogue;
  - the RAM regions, where the build placed them;
  - every segment, where the original ROM had it and where this build put it;
  - the root tables of the maps, the NPC files, the monster sets, the boss files and the resident bank's boss tables,
    the skies and Brian's animations, with every address in them resolved to a segment's edge or to a place in the
    segment that defines it;
  - main's declared variables, where this build put them.

  `tools/test_record_catalogue.py` shows each of its checks catching its fault. The catalogue holds 3,484 images and
  palettes and 9,940 references. The Eltale Texture Tool reads its records to find a changed build's models and maps.
- **The build makes only what the configuration uses**: `./configure` writes rules for the assets the link, the records,
  the PNG-backed arrays and the texts use, and removes what an earlier configuration built and no rule makes any more.
- **Names:** no function was renamed, and no type, constant or macro was removed from the headers. Eight data labels
  became the typed names of what they held: `D_80103528_DA7A98` → `gPakMenuChooseNoteImage`; `gFlameTextures0` →
  `gFlame0Palette0` and the rest of flame kind 0x11's palettes, frames and gaps, `gFlameTextures1` → `gFlame1Palette0`
  and the rest of kind 0x12's; the spell bank's `gSpellBankRaw_0E680` → `gProjTex25`, `gSpellBankRaw_10688` →
  `gProjTex27`, `gSpellBankRaw_12AB0` → `gProjTex10`, `gSpellBankRaw_187D8` → `gProjTex34` and `gSpellBankRaw_18BE0` →
  `gProjTex41`; the 8-byte end-of-display-list command that followed three of those textures stays raw
  (`gSpellBankRaw_10A88`, `gSpellBankRaw_18BD8`, `gSpellBankRaw_18CE0`).
- **Docs:** ARCHITECTURE, ASSETS, BATTLE, CATALOGUE, INTERFACE, MAPS, METHODOLOGY, NPCS, PORTING, PRESENTATION, SAVE,
  TEXT and VIEW, and EFFECTS and MEMORY (new).

## Snapshot 10, 2026-11-29: The asset catalogue, and the presentation overlays in C

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The asset catalogue.** `ninja -f catalogue.ninja build/eltail.jp.catalogue.json` writes the catalogue from the
  build's own definitions: every image and palette the ROM holds (3,388), each with a stable identity (`asset-NNNNN`,
  kept in `tools/asset_ids.tsv` and never reused), where it lies in the original ROM and in this build, its format, and
  the code and data that load or draw it (9,199 references).
  - Its checks compare every asset with the build's bytes and follow each load to the bytes it reads; a problem stops
    it. `tools/test_asset_catalogue.py` shows each check catching its fault.
  - On a changed build it says which assets moved and which changed.
  - The Eltale Texture Tool reads it. [docs/CATALOGUE.md](docs/CATALOGUE.md) describes it.
- **The presentation overlays' code in C**, its C started from earlier work (CREDITS.md) and written in this source's
  names, types and files (CREDITS.md names each function):
  - the title overlay is all C, `TitleScreen_DrawMenu` its last function;
  - the 2D scene engine is all C: its five step functions;
  - the splash and intro overlay: 29 of its 32 functions in C (its frame, its start-up and splash screens, its scene's
    drawing);
  - the epilogue overlay: 20 of its 23 functions in C (its scene's drawing);
  - still in assembly, each with the reason at its `GLOBAL_ASM` line: the intro's and the epilogue's scene players, the
    intro's two Controller Pak questions, the epilogue's frame and its backdrop.
- **The intro's images typed.** The splash and intro overlay holds no image as bytes copied from the ROM: its 31 images
  and 32 palettes are typed pieces of the build (PNG in `assets/intro_overlay/`), each in the form the code that draws
  it reads, named for what it shows, and catalogued. One, `gIntroHolyMagicCenturyText` (192 x 15, "~ The Holy Magic
  Century ~"), is referenced by nothing found: it is typed and named, with no use claimed. The intro's data is in three
  files, as the original's: `intro.c`, `intro_screens.c` and the new `intro_data.c` (its display lists, the 2D scene's
  tables, then the images).
- **Renamed since the last snapshot** (old → new, at the same addresses), for code written against it:
  - functions: none;
  - the intro overlay's 63 images and palettes, named by address until now (`D_80217100_DD12E0` to `D_80268280_E22460`),
    are named for what they show (`gIntroStaffEmblem`, `gIntroNorthKingdom`, `gIntroOrbGlow`, `gIntroCursor` among
    them);
  - variables only one function uses are its statics: the title's `gTitleStickPrev`, `gTitleStickStepY`,
    `gTitleStickStepX` and `gTitleMessageText` (`sStickPrev`, `sStepY`, `sStepX`, `sMessage`) and its
    `D_8020F4DC_DAE9FC` (`sWordCursor`); the intro's `gIntroListIndex`, `gIntroPakCheck`, `gIntroSplashSkipped` and
    `gIntroStep` (`sListIndex`, `sPakCheck`, `sSplashSkipped`, `sStep`);
  - two labels that held no variable are gone: `D_80212244_DCC424` (the padding the compiler gives a file's data) and
    `D_80268480_E22660` (now `Intro_Update`'s own message and jump table);
  - struct members: `Scene2DRect`'s `unk18` and `unk1C` are `tileW` and `tileH`, and it gains `alpha` and `brightness`
    (0x38 bytes, was 0x30);
  - constants and types: none removed. New: `Scene2DOrder`, `SCENE2D_FLIP_S`, `SCENE2D_FLIP_T`.
- **Corrected:** [PORTING.md](docs/PORTING.md)'s count of the ROM by the form each part takes in the source, at the
  current source.
- **New page:** [CATALOGUE.md](docs/CATALOGUE.md).

## Snapshot 9, 2026-11-27: The presentation's data and code, and the porting reference

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The presentation's data from typed sources.** The build writes these from your ROM, and each may change size:
  - the ending's scenes: the scene table, the text pages, the NPC records, and the texts and speakers' names as editable
    text (`assets/event_blob_a/ending.strings.txt`);
  - the staff credits: the camera paths, the credit images and palettes, the image lists and the fourteen scenes;
  - the epilogue's 2D scene tables, and its painting and narration as images;
  - the title's art, and its Controller Pak prompts as editable text (`assets/title_overlay/title_texts.strings.txt`).

  Each data file checks its scene table against its count (`ENDING_SCENE_COUNT`, `CREDIT_SCENE_COUNT`) when it builds,
  and the link checks each file against the RAM it may use. [docs/PRESENTATION.md](docs/PRESENTATION.md) describes them
  and how far each may change.
- **The presentation overlays' code in C:**
  - the epilogue overlay is a C unit, `src/epilogue_overlay/epilogue.c`: 14 of its 23 functions in C;
  - the 2D scene engine, which the intro and the epilogue hold word for word, is one source,
    `src/scene2d/scene2d.inc.c`, that each overlay's unit compiles as its own copy: 13 of its 18 functions in C, the
    other five named and still assembly;
  - the splash and intro overlay: 17 of its 32 functions in C (its entry, its splash screens and the engine);
  - `tools/verify.py` counts the epilogue overlay with the others.
- **The porting reference.** [docs/PORTING.md](docs/PORTING.md) is for anyone taking this source to another platform:
  - the two routes (a recompiler such as N64Recomp, or a native port) and what each must supply;
  - what Clang reports on this C for 32- and 64-bit hosts, and what no compiler shows;
  - the code and data still in assembly, and what form each part of the ROM takes in the source;
  - the game's own defects a port must keep harmless, the platform's assumptions, the forms the matching build needs and
    the hazards only a host has, kept apart;
  - the other decompilation of this game: its C gives this ROM's code function for function, while the two projects' ROM
    files are not shown to be the same.

  `tools/n64recomp.toml` is N64Recomp's configuration for this build: with it and the build's ELF, N64Recomp 598ce20
  recompiles 794 functions (checked locally; the clean rooms do not run N64Recomp).
- **Types corrected**, each leaving the compiled code as it was:
  - `sMapData.encounters` is an `EncounterZoneList*` (was `s32`);
  - `ItemUseHandler` takes a `MonsterBattleData*` first and last (was `s32`);
  - `SpellCollision2` returns a `MonsterBattleData*` (was `s32`), and `CheckIfSpellItemUsable` an `s32` (was `u8`);
  - `gCameraModeHandlers`' entries take the `Camera*`, and `gApplyStatusHandlers`' an `s32` level (was `u8`);
  - three calls pass `MtxF`'s array, as the SDK's prototypes name it;
  - the staff credits' camera paths are `CameraPath` (was `ModelPart`): `SceneEntry.path`, `gCameraPath`,
    `StepCameraPath`.
- **The text encoder** writes one row select where a stated `{row N}` comes before codes and a glyph of row N, as the
  game's data does. Its earlier versions wrote two, so a source text of that form kept from them builds a byte shorter
  ([docs/TEXT.md](docs/TEXT.md)).
- **Credits:** where the leads on the retail overruns came from is corrected in CREDITS.md.
- **Renamed since the last snapshot** (old → new, at the same addresses), for code written against it:
  - functions: none renamed. The intro's and the epilogue's functions, which carried splat's default names
    (`func_<address>_<ROM offset>`), have names (`Intro_*`, `Epilogue_*`, declared in `include/game/intro.h` and
    `include/game/epilogue.h`), all but one of the epilogue's (`func_8020E9C8_E24F88`);
  - the title overlay's 24 images, palettes and texts, named by address until now (`D_8020F510_DAEA30` to
    `D_80226D18_DC6238`), are named for what they show (`gTitleLogo`, `gTitlePushStart`, `gTitleMenuWords`,
    `gTitleYesText` among them);
  - the intro overlay's 12 variables and buffers (`D_80212230_DCC410` to `D_80276F40_E31120`) are named (`gIntroTimer`,
    `gIntroStep`, `gIntroSlots`, `gIntroDisplayLists` among them);
  - the ending's data: `gEventBlobARaw_00000` → `gEndingScene0Page0Name`, `gEventBlobARaw_013E8` → `gEndingScene0Pages`
    (the piece is typed: `include/ending_data.h`);
  - struct members, the 2D scene format's, named from the code: `Scene2DCue`'s `unk00`, `unk04` and `unk08` are `flags`,
    `x` and `y`, and `frames`; `Scene2DSprite`'s `unk00`, `unk02`, `unk20`, `unk22` and `unk24` are `cueList`, `delay`,
    `cue`, `slot` and `anchor`; `Scene2DHeader` holds its sprite lists as `Scene2DSpriteList` records; `Scene2DSlot`, a
    byte array until now, is typed member by member;
  - constants and types: none was removed from the headers. New: `CameraPath`, `Scene2DSpriteList`, `Scene2DRect`, the
    2D scene's flags (`SCENE2D_`), `ENDING_SCENE_COUNT`, `CREDIT_SCENE_COUNT`, `SPEAKER_NAME_SIZE`.
- **New pages:** [PRESENTATION.md](docs/PRESENTATION.md), [PORTING.md](docs/PORTING.md).

## Snapshot 8, 2026-11-25: The world's shared art, movement and the world collision, and the assembly functions typed

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The world's shared art from typed sources.** The build writes these from your ROM as it does the maps (textures,
  vertex runs, display lists and records):
  - the shared world blocks: gameplay_common, interiors_common, field_shared and the six region blocks;
  - the eight skies, with segment 1's sky lists;
  - the Start menu's Map page: its six region images and four word cards.

  Every map's reference into a shared block is that block's own record name. The maps that follow gameplay_common and
  interiors_common in RAM are linked where those blocks end, so a shared block can grow and the maps move with it. The
  game's C names the 174 addresses it used to write as numbers into these blocks and the Map page. Two tools help:
  - `tools/shared_assets.py` lists each shared record and what uses it;
  - `tools/gfx_census.py` also reads the shared blocks.

  [docs/MAPS.md](docs/MAPS.md) and [docs/ASSETS.md](docs/ASSETS.md) describe the shared blocks and how to change and
  grow them, and [docs/INTERFACE.md](docs/INTERFACE.md) the Map page.
- **Movement and the world collision.** The collision service every mover calls (`PollWorldCollision`), the maps'
  collision faces and Brian's step are named:
  - the faces' flags (`FACE_FOR_`, `FACE_CAMERA_SETUP`, `FACE_FLOOR_KIND`, `FLOOR_KIND_`);
  - the polls' masks (`POLL_MASK_`, `COLLISION_`, `POLL_NO_FLOOR`);
  - Brian's step (`MoveBrian`), the floor normal, the shadow's direction and the props' floor normals;
  - the state handlers' type (`BrianStateHandler`).

  [docs/MOVEMENT.md](docs/MOVEMENT.md) covers:
  - the service's contract for every caller, and the collision data;
  - Brian's step frame by frame (measured in an emulator on the original ROM, or read from the code), and the doors;
  - how to change movement and collision, and what a port that steps the logic more often must scale.
- **The assembly functions typed and sized.** The splat configuration writes an end label after every function it
  disassembles, and `include/macro.inc`'s `endlabel` gives the function its type and size; the boot entry has one by
  hand.
  - The linked ELF now describes every assembly function as it does the C ones, so a tool that reads it needs no sizes
    of its own. Checked with N64Recomp 598ce20: given only the entrypoint, it recompiles the build's ELF as it is.
  - `configure.py` keeps the end labels out of the assembly that asm-processor compiles into C units.
  - The libultra exception-handler routine at 0x8003F594 is `send_mesg`.
- **Renamed since the last snapshot** (old → new, at the same addresses), for code written against it:
  - functions: `BrianBattleMovement` → `MoveBrian`, `func_8003F594` → `send_mesg`;
  - variables: `gShadowSizes` → `gPropFloorNormals` (it holds the props' floor normals);
  - struct members: `ActorTransform`'s `shadowXRot`, `shadowYRot` and `shadowZRot` → `floorNormalX`, `floorNormalY` and
    `floorNormalZ`; `ShadowRec`'s `xrot`, `yrot` and `zrot` → `normalX`, `normalY` and `normalZ`;
  - constants and types: none was removed from the headers. New: the collision's flags and masks (`FACE_`,
    `FLOOR_KIND_`, `COLLISION_`, `POLL_`), `BrianStateHandler`, and the Map page's image constants (`MAP_PAGE_`).
- **New page:** [MOVEMENT.md](docs/MOVEMENT.md).

## Snapshot 7, 2026-11-22: The interface, the audio and the view

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The interface's data from typed sources.** The build writes it from your ROM as images, C records and text:
  - main's interface art (the window art, the menu sheet, the background, the gauges) as images;
  - the save and title pages' texts and tables, one C unit whose texts are an editable strings file
    (`assets/save_menu.strings.txt`), encoded at build time by the new `textrecords` segment type;
  - in the cutscene bank, the HUD's art, the item icons, the item records, the Wings' destinations, and the item names
    and descriptions as editable text (`assets/items.strings.txt`). A text may change length: the arrays after it move
    and every pointer to one follows. The HUD's records and lists stay binary pieces of your ROM.
    [docs/INTERFACE.md](docs/INTERFACE.md) covers the Start menu, the save pages, the message windows, the HUD, the
    inventory and item use, and how the 2D layer draws.
- **The audio.** The sounds and songs are named (`include/game/sound_ids.h`), and the 70 sound scripts are written as
  steps (`SS_` macros). The music and sound-effect banks are typed as libultra's records (the new `audiobank` segment
  type), and the sequence bank is split into its 44 songs, each its own file (`seqbank`).
  - `tools/cmf.py` turns a song into a standard MIDI file and back. It writes no pattern compression, so an edited song
    is larger than the original.
  - The build refuses a song longer than the game's 0x8000-byte buffer.
  - The samples stay your ROM's compressed bytes. [docs/AUDIO.md](docs/AUDIO.md) describes the driver, the vocabulary,
  the scripts, the banks, and how to change a song or a sound.
- **The view.** The camera's modes, flags and shakes, the field of view, the lights and the time of day are named, and
  the frame block's matrix pool is typed with its real size (550 matrices). [docs/VIEW.md](docs/VIEW.md) follows a frame
  from the camera to the display list, describes the props' cull, and says what a port must change for a wider picture
  or a higher frame rate. `tools/gfx_census.py` counts what the display lists use, from the typed data, from the C, or
  from frames you capture. It does not render, and its counts cover only what it reads.
- **Renamed since the last snapshot** (old → new, at the same addresses), for code written against it:
  - functions: `FadeSkyPalette` → `FadeMapPalette`;
  - variables: `gSkyFadedPalette` → `gMapPalette`, `gSkyFadePalettes` → `gMapDayPalettes`, `gSkyPaletteWanted` →
    `gMapPaletteWanted`, `gSkyPaletteCurrent` → `gMapPaletteCurrent`, `gSkyPaletteKeys` → `gMapPaletteKeys`,
    `gSkyFadeLeft` → `gMapPaletteFadeLeft`, `gSkyFadeTotal` → `gMapPaletteFadeTotal`, `gSkyFadeFrom` →
    `gMapPaletteFadeFrom`, `gSkyFadeTo` → `gMapPaletteFadeTo`, `gSkyFadeOut` → `gMapPaletteFadeOut`, `gDefaultCamera` →
    `gSavedCamera`, `gViewConeHalf` → `gFieldOfView`, `gViewTanHalf` → `gTanHalfFieldOfView`, `gMenuSheetPixels` →
    `gMenuSprite00`;
  - the save and title pages' 50 texts, labels and place names, named by address until now (`D_8006C0C0` to
    `D_8006CC28`), are named for what they say (`gSaveTextLoading`, `gSaveLabelYes`, `gSavePromptOverwrite`,
    `gSaveModePromptRepair`, `gTitleModePromptQuit`, `gSavePlaceName00` to `gSavePlaceName16` and `gSavePlaceNames`,
    among them; `include/interface_data.h` declares them all); `D_8006C938`, `D_8006C93C` and `D_8006C940` are gone (no
    code used them: they are elements of `gSaveModePromptTexts`);
  - constants and types: none was removed from the headers. New: the sounds and songs (`SFX_`, `SONG_`), the camera's
    modes and shakes (`CAMERA_`), the light record's flags (`LIGHT_`), the day's and the play time's constants, the
    Start menu's pages and states (`MENU_`), the matrix pool's size (`MATRIX_POOL_SIZE`, `EFFECT_MATRIX_LIMIT`), the
    bank file's record types (`include/audiobank.h`) and the item handlers' types.
- **What the C holds.** Two more display lists are C data in the units that use them: the render state for text and the
  menu sprites (`gMenuRenderDL`) and for the staff credits' images (`gCreditImageGfx`). The README's list counts 24
  display lists and about 69 KB of initialised data.
- **New pages:** [INTERFACE.md](docs/INTERFACE.md), [AUDIO.md](docs/AUDIO.md) and [VIEW.md](docs/VIEW.md).

## Snapshot 6, 2026-11-20: The game's data from typed sources, the systems documented, and every declaration in a header

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The game's data is built from typed sources.** The build writes it from your ROM as C, text and images, and it can
  be changed and rebuilt:
  - all 36 maps (their records, display lists, vertices and textures);
  - the NPC files (their models, animations and name pools);
  - the spell bank;
  - Brian's model and his 30 animation files;
  - the dialogue bank, as editable source text that the build encodes;
  - the dialogue font's sheet and the text palettes. The maps' shared blocks stay binary, locked by the linker because
  the maps hold addresses inside them. [docs/ASSETS.md](docs/ASSETS.md) covers every family.
- **Kept changes of every kind.** `tools/asset_patches.py` now keeps a change to a display list, a vertex run, an image
  (kept whole) or a text source, not only to a record file, and `./configure` refuses to overwrite an edit that is not
  kept. `tools/n64crc.py` fixes a changed ROM's boot checksum.
- **The game's state in C.** The game-owned variables of the main image are defined in C, in the units that own them;
  some of main's data stays binary pieces of your ROM, named by address. Every variable, every shared type and every
  function called from another file has one declaration, in a header.
  - **IDO 5.3's `.bss` order** depends on how many declarations precede each variable. It is kept by a padding macro
    (`BSS_ORDER_PAD`) that `tools/bss_order.py` computes from the compiler's own front end, and the build checks it.
  - **The declaration rules** are checked by `tools/check_decls.py`; [docs/DECLARATIONS.md](docs/DECLARATIONS.md)
    describes both.
- **The Controller Pak manager** that runs at boot is a C unit (`src/pak_menu_module/`): 14 of its 16 functions are in
  C. The save format is checked by the build (`tools/save_format.py`), and `tools/eltale_save.py` reads and edits saves
  in a Controller Pak image.
- **The game's two text encodings.** `text/encoding.json` defines the dialogue font. `text/hud_font.json` defines the
  HUD font: the monsters', bosses' and spells' names, read cell by cell from the ROM. `tools/text_codec.py` implements
  both, and `tools/test_hud_text.py` checks every HUD string. [docs/TEXT.md](docs/TEXT.md) gives the names as the game
  spells them and how each glyph table was established.
- **Names and documentation.**
  - The battle system, the game's modes, places and NPC events are named for what the code shows.
  - Names the code showed wrong were corrected. The end of the game is three modes: the ending's scenes (`EndingLoop`),
    an epilogue (`EpilogueLoop`; its overlay's segment keeps the historical name `credits_overlay`) and the staff
    credits (`StaffCreditsLoop`).
  - **Renamed since the last snapshot** (old → new, at the same addresses), for code written against it:
    - functions: `AfterCreditsLoop` → `StaffCreditsLoop`, `CreditsLoop` → `EpilogueLoop`, `SaveModeLoop` → `MenuLoop`,
      `LoadOvl_Ending` → `LoadOvl_Epilogue`, `ResetEndingScenes` → `ResetSceneSequence`, `StartScene` →
      `StartSequenceScene`, `StepEndingScene` → `StepSequenceScene`, `EndEndingScene` → `EndSequenceScene`,
      `StartEndingText` → `StartNPCTextFromRAM`, `BrianState_Escape` → `BrianState_Victory`, `StartBrianArrival` →
      `StartBrianDeparture`, `EnemyHitReaction` → `EnemyIdle`, `TryReadSign` → `FindSignTarget`, `FindFreeEffectSlot` →
      `StartDustEmitter`, `CheckIfInventoryFull` → `InventoryHasRoom`;
    - variables: `gEndingNpcText` → `gOpeningSpeechText`, `gLoadScreenTexts` → `gSaveModePromptTexts`,
      `gSaveScreenTexts` → `gTitleModePromptTexts`, `gWalkingObjectCount` → `gWalkingNpcCount`, `D_8004E1C8` →
      `gSparkleVertices`, `gEntrance` → `gPendingWarp.entrance`; `D_8008A184` is gone (declared a display-list pointer,
      it is a byte inside `gDust`);
    - constants and types: `MODE_PAUSED` → `MODE_MENU`, `MODE_CREDITS` → `MODE_EPILOGUE`, `MODE_AFTER_CREDITS` →
      `MODE_STAFF_CREDITS`, `unk803a9190s` → `WingDest`; placeholder types that no code used were removed.
  - New pages: [ARCHITECTURE.md](docs/ARCHITECTURE.md), [GAME_FLOW.md](docs/GAME_FLOW.md), [BATTLE.md](docs/BATTLE.md),
    [MAPS.md](docs/MAPS.md), [NPCS.md](docs/NPCS.md), [PLAYER.md](docs/PLAYER.md), [SAVE.md](docs/SAVE.md),
    [TEXT.md](docs/TEXT.md) and [DECLARATIONS.md](docs/DECLARATIONS.md).
- **File names.** The file that holds the staff credits' scenes, named `game/ending` until now, is
  `src/game/staff_credits.c`, with its header; the ending's scenes are `src/game/ending_text.c`.
  `src/pak_menu_module/pak_menu.c` and `src/brian_model/brian_model.c` are new.
- **`./configure` picks its Python**: `$PYTHON`, else the repository's `.venv`, else `python3`.
- **What the C holds, listed in full.** The C holds 22 display lists and the vertices of five quads, 21 and four of
  which were C data in the last snapshot already; the README's list at the top now names them (it said the repository
  held no graphics). No texture is held in C: the build includes them from your ROM, the spirit sparkle's four frames
  too (a `GLOBAL_ASM` block in `src/game/spirits.c`, as `src/game/sound.c` includes the flames' art).
- **`tools/verify.py` reads the `GLOBAL_ASM` blocks too.** A block in the C may include data from your ROM (`.incbin`)
  and nothing else, and the report counts the blocks and their bytes. Before, the check looked for the `#pragma` form
  only, so a block holding code would have passed it.
- **`tools/image_converter.py` is new.** It was written for this repository from the N64 texel formats and replaces the
  converter that came from papermario's image build script ([CREDITS.md](CREDITS.md)), which the earlier snapshots hold.
  The command line the build uses is the same, and so are the bytes: every image the earlier converter read correctly,
  edited or not, converts as before. An image it cannot convert as asked is now refused with a message: 16-bit samples;
  greyscale or an `sBIT` chunk below 8 bits; a CI format given an image without a palette; a `ci4` index above 15; an
  odd width in a 4-bit format. The formats `rgba32`, `ia8`, `ia16` and `palette` and the vertical flip, which nothing
  used, are gone.

## Snapshot 5, 2026-11-14: Typed animation records, the monster sets, and keeping a change

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **The boss files' animation records are typed C.** splat wrote them as data words in assembly. Now this repository's
  splat extension, the `anim` segment type (`tools/splat_ext/anim.py`), writes the 933 records of the 8 boss files, when
  you build, as C arrays of the project's own types (`ModelKeyFrame`, `ModelPart`, `AnimEntry` in
  `include/quest_types.h`), whose layouts `tools/c_layout.py` reads from the headers: a pointer is the name of the
  record it leads to, a float a decimal.
- **The six monster sets are built from typed sources** (67 monsters). Each model's animation records, and each set's
  monster records (every monster's AI options and base data with its stats, the table of animation tables, the name
  table and the names), are typed C through the same types (`MonsterBaseData`, `EnemyAIOption`; the `records` type,
  `tools/splat_ext/records.py`). The models are display lists, vertices and textures (517 RGBA16 and 3 I4;
  `configure.py` now converts I4 and I8 images). `include/monster_sets.h` declares every record, and `gMonsterSets`
  points into the sets by their symbols.
- **Raw data stays raw** in the monster sets: what nothing the game's C code is known to read as a type is declared
  `RawWord` or `RawByte`, with no type claimed. Tables whose length no field or constant states are typed over the range
  the code is shown to index, and each is marked "inferred length". The boss files' records are all typed.
- **Keeping a change**: `python3 tools/asset_patches.py save FILE` keeps a change to a record file as a patch in
  `asset_patches/`, and every extraction applies it exactly or stops. Textures, vertices and display lists have no such
  step: an edit to them is lost at the next `./configure`. [docs/ASSETS.md](docs/ASSETS.md) describes the files, the
  patches, the limits and what was tested.
- **Size limits**: the linker refuses a monster set that would overwrite the NPC areas' actor data (0x802A0000), as it
  does a boss file that would overwrite the depth buffer.
- **`./configure` stops when splat fails.** Before, `configure.py` went on, and the build used whatever files an earlier
  split had left.

## Snapshot 4, 2026-11-12: Headers, modified builds, the boss files and the title and intro overlays

The ROM still builds byte-identical; the figures for the main image are unchanged.

- **One header per file.** Every function another file calls is declared once, in the header of the file that defines it
  (`include/game/<file>.h`, `include/sched/nnsched.h`, `include/game/title.h` and `intro.h` for the overlays), copied
  from its definition, and each file includes its own header, so the compiler checks those definitions against the
  declarations their callers use. Before, each C file declared what it called itself (680 declarations of 467
  functions). Corrected on the way: `DrawModel`'s matrix parameter (six files declared it `s32`) and `UseSpellItem`'s
  parameter (`MonsterBattleData*`, as the other item handlers take). A few calls in the original pass an argument list
  the definition does not take, or compile differently under its prototype; the files that make them declare those
  functions themselves without a prototype (`src/game/spells.c` calls three with no declaration in scope), and say why
  (`RULE-EXCEPTION R25`). [docs/METHODOLOGY.md](docs/METHODOLOGY.md) lists the other declarations a C file keeps.
- **Global variables** are still declared by each file that uses them: moving a declaration into a shared header changes
  the order IDO gives a file's `.bss`, and with it the ROM. [docs/METHODOLOGY.md](docs/METHODOLOGY.md) explains.
- **Header dependencies**: after you edit a header, `ninja` recompiles every file that includes it (`tools/c_deps.py`
  lists them; before, only a clean build did).
- **objdiff**: `objdiff.json` lists every C file in `src/game/`, `src/sched/` and `src/libultra/` (the main image's 40
  units and the cutscene bank's two data files); one with a long path, `src/libultra/createmesgqueue.c`, was missing.
  The overlays' C files are built for objdiff but not listed.
- **The boot code's and the scheduler's state** are defined in `src/game/boot.c` and `src/sched/nnsched.c`, each array
  with its size, and the threads are started with `STACK_TOP(stack)`: the size is no longer written in the call. The
  boot stack is named (`gBootStack`).
- **Constants**: `src/game/hud.c` writes its doubles as values (`-3.141592653589793`, ...); 89 extern declarations their
  files never used are gone.
- **Modified builds**: code and data can change size in any C file and the game still boots and plays (every reference
  follows the layout; the linker checks main's RAM limit and the overlays' room). `asm/entry.s`, the boot entry, is kept
  by hand so its `.bss` clear takes its size from the linker.
- **The SDK library inside the main image** is identified: 179 more functions carry their SDK names.
  [docs/PLATFORM.md](docs/PLATFORM.md) is the platform boundary that came of it: the library services the game uses, at
  375 call sites, what the code assumes about the hardware, notes for a port, and how the 329 library functions were
  identified (verified 284, probable 24, unresolved 21), with the evidence for each probable and unresolved one. The
  behaviour it describes is read from the code, not observed running.
- **Main's data tables** (the start menu's textures and tables, the sound effects' scripts) are C.
- **The 8 boss model files** are built from typed sources: splat writes their animation records, display lists, vertices
  and textures from your ROM when you build (`include/boss_files.h` names their symbols); the cutscene bank's boss
  tables are C (`src/game/boss_tables.c`, `src/game/boss_anims.c`).
- **The title screen overlay** is three C files (`src/title_overlay/`), 7 of its 8 functions in C, and **the splash and
  intro overlay** two (`src/intro_overlay/`): its data, its scene tables (`include/scene2d.h`) and its structure in C,
  its 32 functions still assembly from your ROM. Their figures are counted apart from the main image's.

## Snapshot 3, 2026-11-10: Documentation

No change to the source or the build.

- **A ROM map**, [docs/ROM_MAP.md](docs/ROM_MAP.md): every block of the ROM with what it holds, the function that loads
  it and the RAM it goes to; the pointer tables that index the data; the C types that describe it; the code outside the
  C; and the open questions.
- **The README** has a quick start, a guide to where to start reading the code, and an index of the documentation.
- **The figures' scope**, stated precisely: they cover the CPU code at ROM 0x1000-0x4C580. Code elsewhere in the ROM
  (the RSP microcode, the overlays and other blocks loaded at run time) is copied from your ROM as binary data and
  counted by none of them.
- [docs/METHODOLOGY.md](docs/METHODOLOGY.md): the comments on the R25 exceptions cite R25 (it said two cited R5), and
  `tools/verify.py` measures the code figures (it said all of them).
- `.gitattributes`: `include/macro.inc` counts as assembly in GitHub's language statistics.

## Snapshot 2, 2026-11-10: Names, types and data structures

The compiled code is unchanged: these are names, types, a symbol's address and comments, and the ROM still builds
byte-identical. 18 files: 15 C units, `include/quest_types.h`, `symbol_addrs.txt` and `undefined_syms.jp.txt`.
Placeholder member accesses in `src/` (`->unk…`, `.unk…`) went from 236 to 96.

- **Actor state.** `ActorTransform`, the block at the head of Brian's and every enemy's battle data
  (`MonsterBattleData`) and the transform in every NPC and map object, has its last placeholder members named from the
  code that sets and reads them:
  - `rootX`..`rootZ` and `rootMoveX`..`rootMoveZ`: the animation's root position and its move since the last frame
    (ApplyRootMotion). A map object keeps its use point there instead.
  - `stateFlags` (was `unk60`), with its bits as named constants at every use: `ACTOR_BUSY` (in an action: input, the
    battle turn and the Start menu wait for its end), `ACTOR_NO_MELEE_HIT`, `ANIM_LOOPED`, `ANIM_CHANGED`,
    `NPC_WIDE_TALK` and `MAPOBJ_OPENING`.
- **`StartBrianHit` is `StartBrianDodge`.** It runs only when an attack misses Brian (the melee agility check, a missed
  spell). Being hit is `DamageBrian`.
- **The frame's matrices** (`mkst`): `list` (the projection, the HUD's orthographic projection and the view: the draw
  functions' matrix list) and `drawMtx` (one matrix per draw from there on).
- **Monster and boss data**, checked against the game's data (all 67 monster records, the 8 boss records and their 128
  AI options):
  - `AI_ACTION_SPELL`: bit 15 of an AI option's action tag marks a spell. The bits below it are the spell, and in a boss
    battle the low byte also names the boss effect script.
  - Types by their uses: `gBossNames` is a table of name pointers (`u8*[]`); `gFieldMonsterAnims`, `gFieldEnemyNames`
    and `MonsterSet.namePtr` are `AnimEntry**` and `u8**` (were `void*`).
  - `MonsterBaseData`: `monsterID` is each record's own index, used for both the model and the name. `currHP` equals
    `maxHP` and `currMP` / `maxMP` are 0 in every record; SpawnEnemy and SpawnBoss start an enemy's MP from its max HP.
    Fields that are 0 everywhere and never read are marked as such.
  - **`BossData` is `BossPlacement`**: one record of `gBossPlacements[8]`, with the map, submap, boss file, the model's
    animation table (`anims`), the position and the facing (`x`, `z`, `yrot`; were `x`, `y`, `z`).
  - **`gBossTalkRadii`** is now at its first radius, 0x803AB490 (was 0x803AB48C), and IsNearBoss reads
    `gBossTalkRadii[gBossLoaded - 1]`: `gBossLoaded` is the placement + 1. The code forms the address one radius before
    the table, so splat names only that folded address, and the symbol is defined in `undefined_syms.jp.txt` as well.

## Snapshot 1, 2026-11-07: First publication

The matching decompilation: all 530 tracked compiled C functions byte-matched (224,616 bytes), built with the original
compiler (IDO 5.3) into the byte-identical ROM from your own copy of the game. The hand-written boot entry and the SDK
library code (27.1% of the ROM's executable code) are kept as assembly, outside those figures. The C files are named by
what they hold (README, "Source file names"); the setup fetches and checks the toolchain, and `tools/verify.py`
recomputes the figures from your build.
