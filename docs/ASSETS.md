# The game's data: extraction and editing

[Documentation](README.md) · Data and tools

`./configure` extracts the game's data from your ROM into `assets/`, mostly as C source, text and images. `ninja` then
compiles those files together with the code in `src/`. Without changes, the result is byte-identical to the original
ROM. This page explains the layout of `assets/`, how to edit a file and preserve the change, and how to find out what
else a change affects. The page of each system describes its formats and limits.

**Where to find the rest.** [ADDING_CONTENT.md](ADDING_CONTENT.md) follows one addition through every system it
involves. [MODELS.md](MODELS.md) explains how to change the colours and the shape of a model.
[NEW_FILES.md](NEW_FILES.md) explains how to add C files and images of your own. [CATALOGUE.md](CATALOGUE.md) describes
the machine-readable list of all assets.

**On this page:** [What ./configure writes](#what-configure-writes) · [Changing a file, and keeping the
change](#changing-a-file-and-keeping-the-change) · [After an update of this
repository](#after-an-update-of-this-repository) · [A picture of another size](#a-picture-of-another-size) · [What else
a change affects](#what-else-a-change-affects) · [Before you share your changes](#before-you-share-your-changes) · [How
the records are written](#how-the-records-are-written) · [How the original stored its
graphics](#how-the-original-stored-its-graphics) · [Limits](#limits)

## What `./configure` writes

The directory structure follows the game's content. Each monster, person and map has a folder under its own name. Files
used by several of them are in a `shared/` folder at the same level, stored once, as in the ROM.

| Folder in `assets/` | What it holds | Its page |
|---|---|---|
| `actors/brian/` | `model/`: Brian's display lists, vertices and textures (his model's tables are source, `src/actors/player_model.c`). `animations/`: his 30 animations, a file each, by number and use (`01_walk.anim.inc.c`) | [PLAYER.md](PLAYER.md) |
| `actors/monsters/<name>/` | a monster's model: its animation records (`*.anim.inc.c`), display lists (`dl_<n>.gfx.inc.c`), vertices (`vtx_<n>.vtx.inc.c`) and textures (`.png`) | below; what the records say: [MONSTERS.md](MONSTERS.md) |
| `actors/monsters/shared/set_<n>/` | what the monsters of one of the six sets share. `monster_data.records.inc.c`: each one's stats and moves, the set's tables and its monsters' names. Animation records, lists and pictures that two or more of them use | [MONSTERS.md](MONSTERS.md) |
| `actors/bosses/<name>/`, `actors/bosses/` | each of the 8 bosses' model, as a monster's; `boss_data.records.inc.c`: the stats, moves, cameras and talk distances of all of them | [MONSTERS.md](MONSTERS.md) |
| `actors/people/<place>/<name>/` | a person's model, under the place where they are met. `travellers/`: those who are met in more than one, such as Shannon | [NPCS.md](NPCS.md) |
| `actors/people/shared/` | `area_<n>/`: the names of an area's people as source text (`names.npcnames.txt`) and what its models share. `held_objects/`: what people hold, and a few pictures that most of them use | [NPCS.md](NPCS.md) |
| `world/maps/<nn>_<name>/` | a map: its records (rooms, doors, people, chests, fights), display lists, vertices and textures | [MAPS.md](MAPS.md) |
| `world/shared/<block>/` | what several maps draw: the doors, trees and furniture of a region, of the fields or of the interiors | [MAPS.md](MAPS.md) |
| `world/skies/`, `world/palettes/` | the skies' pictures with their palettes for the times of day, and their domes; the three palettes that the maps' 8-bit textures fade between through the day, and one that the game turns a step each frame and draws nothing with | [VIEW.md](VIEW.md#lights-fog-the-sky-and-the-time-of-day) |
| `world/effects/` | the flames, the map dust, the second dust and the spirit's sparkle, which `src/world/map_tables.c` and `src/world/spirits.c` include in their data | [EFFECTS.md](EFFECTS.md) |
| `battle/spells/` | every spell's record, the record of its look, its name | [SPELLS.md](SPELLS.md) |
| `battle/effects/` | what spells and blows draw: particles, projectiles, their models, materials and palettes | [EFFECTS.md](EFFECTS.md) |
| `interface/` | `hud/`, `windows/`, `menus/` (the menu sheet, the background, the gauges), `items/` (the item records and their texts; `icons/`), `map_page/` (the six region maps and the four word cards), `save_menu/`, `pak_menu/` (the Controller Pak manager), `title/`, `fonts/` | [INTERFACE.md](INTERFACE.md), [SAVE.md](SAVE.md), [PRESENTATION.md](PRESENTATION.md), [TEXT.md](TEXT.md) |
| `cutscenes/` | `intro/`, `ending/`, `staff_credits/`, `epilogue/`: their pictures, records and texts | [PRESENTATION.md](PRESENTATION.md) |
| `text/` | what people and signs say (`npc.dialogue.txt`, `signs.dialogue.txt`), the bosses' names and words, the opening speech | [TEXT.md](TEXT.md) |
| `graphics/setup/` | the render setups that the game's own code begins a drawing with | [VIEW.md](VIEW.md) |
| `audio/` | `music_bank.audiobank.inc.c`, `sfx_bank.audiobank.inc.c`: the two banks' records, each wavetable naming its sample. `samples/`: 75 sounds as WAV files. `songs/`: the 44 songs. `*.samplebank.s`, `songs.seqbank.s`: the tables that join them | [AUDIO.md](AUDIO.md) |
| `raw/<block>/` | bytes of the ROM that stay binary: padding, end-command words (a display list's end command that stands alone between two stored items), content that nothing reads | below |

The folder names do not show three details:
- **A model is not always one file.** A monster's, a boss's or a person's animation records are usually one file,
  `animations.anim.inc.c`. But the original laid some out together: 7 of the 273 animation files hold the records of two
  models and stand in `shared/` (`anims_<nn>.anim.inc.c`), and 25 of the 212 models have theirs in more than one file.
- **Some models are in the ROM but are not used in the game.** `actors/people/unplaced/` contains models that no map
  places, named by their position in the ROM. The `unused/` folders of people and of monsters contain data that no model
  refers to.
- **Folder names are English names chosen for navigation.** [WORLD.md](WORLD.md#names) gives the source of each.

**Use the index to locate an asset.** The build stores the index in the asset catalogue, and `tools/asset_index.py`
searches it:

```
$ .venv/bin/python3 tools/asset_index.py find were hare
Were Hare (ウェアラビット): a monster
  identity   entity-00002; in the C, MONSTER0_WERE_HARE
  files      assets/actors/monsters/were_hare/ (30 of its own, 1 shared)
  ...
$ .venv/bin/python3 tools/asset_index.py uses assets/actors/people/shared/held_objects/tex_01.i4.png
```

`find` lists the files of a monster, person or other entity, its records and their rows, the purpose of each animation,
its moves, and the rooms where it appears. `uses` shows what a change to a file affects: the display lists, records and
code that refer to it, and the people or monsters it belongs to. [CATALOGUE.md](CATALOGUE.md#the-index) describes all
the commands and the data behind them.

Every file in `assets/` has an identity that does not change when a later version gives the file another name or folder
([CATALOGUE.md](CATALOGUE.md#identity)). The catalogue also holds, for every image and palette, its uses by the game's
lists, code and tables, and for programs the root tables, every block with where the build put it, and the layouts of
the records ([CATALOGUE.md](CATALOGUE.md#records)).

Every record is a symbol in `symbol_addrs.txt`, declared with its C type in its family's header (`src/world/map_data.h`,
`src/battle/spell_data.h`, `src/interface/interface_data.h`; in `src/actors/`, `npc_data.h`, `monster_data.h`,
`boss_data.h` and `player_model.h`); the images' and raw pieces' names are in `undefined_syms.jp.txt`. The names are
structural: by file, set, map or model and index (`gMonSet0Mon10Anim0Part00Keys`, `gMonSet0BaseData`).

**Some content remains as binary files:** content that nothing in the game reads, the end-command words between stored
items, padding, and the SDK's code and data. These files are in `assets/raw/`, grouped by block.
`python3 tools/check_raw_pieces.py` accounts for every one of them. It recognizes zeros and end-command words from the
bytes, and looks up the rest in `tools/raw_pieces.tsv`, which describes each unread piece and why it has not been
converted to source. A piece without either explanation fails the check, so content that the game loads cannot remain
binary unnoticed. `tools/asset_patches.py` does not keep an edit to a binary piece.

The records are written by this repository's own splat segment types (`tools/splat_ext/`, which splat loads through
`extensions_path` in `eltail.jp.yaml`). They take each record's layout and field names from the project's C types, which
`tools/c_layout.py` reads from the headers. So the headers are the one definition of these formats, for the build and
for the tools alike. A member's array size is a number or a name that an integer `#define` in the headers read gives
(`SpellDef.effects[STATUS_SLOT_COUNT]`). splat's own types write the display lists, vertices and textures, and each
texture is declared in the format the game draws it in.

## Changing a file, and keeping the change

`./configure` regenerates `assets/` from the ROM every time it runs, which would discard your edits.
`tools/asset_patches.py` saves them as *kept changes* under `asset_patches/`, at the same relative path, and the next
extraction applies them again:

- **Text** (records, display lists and vertices) is saved as a unified diff against the generated file. An unmodified
  copy of that file is at the same path under `assets/.original/`.
- **An image** is saved as a complete PNG, with a `.base` file that identifies the image it replaces. Its size may
  change if you also change everything that loads it ([below](#a-picture-of-another-size)).
- **A sound** (a sample's WAV file under `audio/samples/`) is saved in the same way. Its length may change if you also
  adjust the codebook and loop of the wavetables that play it ([AUDIO.md](AUDIO.md), "A sample").
- **Source text** (the dialogue bank and the NPC files' names) is saved as a diff, like other text. The build encodes
  it.

1. Run `./configure` once, so that `assets/` exists.
2. Edit a generated file: a value in a monster's record, a keyframe in an `animations.anim.inc.c`, a texture, or a line
   of dialogue in `assets/text/npc.dialogue.txt`. Check first [what else the change
   affects](#what-else-a-change-affects).
3. Save the change with `python3 tools/asset_patches.py save FILE`, or use `save --all` for every edited file. Songs and
   binary pieces cannot be saved this way (below).
4. Run `ninja`. It writes the changed ROM to `build/eltail.jp.z64` and then compares its SHA-1 with the original's. A
   changed ROM is expected to fail this comparison (`build/eltail.jp.z64: FAILED`). If `ninja` stops with an error and
   the output does not contain that line, the build itself has failed, and the ROM in `build/` does not contain your
   change ([Building a modified game](BUILDING.md#building-a-modified-game)).
5. Update the boot checksum in the ROM's header with `python3 tools/n64crc.py build/eltail.jp.z64`. The console's boot
   code calculates a checksum over ROM 0x1000 to 0x101000, which contains the main program's code and data, and does not
   start the game if the result differs from the two words at 0x10. Even a change to later data can affect that range:
   if the data changes size, everything after it moves, and the main program's references to it change. The tool
   rewrites the two words only if necessary. With `--check` it only compares them.

**A complete example.** The Were Hare, a monster of the Holy Plains, starts a fight with 9 HP. Its record is in
`assets/actors/monsters/shared/set_0/monster_data.records.inc.c`. The comment above the table names the fields in order
(`monsterType`, `monsterID`, `currHP`, `maxHP`, ...), and the row begins:

```c
    /* MONSTER0_WERE_HARE   */ { BODY_ON_GROUND, MONSTER0_WERE_HARE, 9, 9, 0, 0, 5, 1, ...
```

The second 9 is `maxHP`. Change it to 18, then save the change and build:

```
$ python3 tools/asset_patches.py save assets/actors/monsters/shared/set_0/monster_data.records.inc.c
assets/actors/monsters/shared/set_0/monster_data.records.inc.c: saved asset_patches/actors/monsters/shared/set_0/monster_data.records.inc.c.patch (+1 -1 lines)
$ ninja
(what it does, step by step)
build/eltail.jp.z64: FAILED
sha1sum: WARNING: 1 computed checksum did NOT match
(a check of the variables' order, in case that was the reason)
$ python3 tools/n64crc.py build/eltail.jp.z64
build/eltail.jp.z64: header checksum E13AE2DC 4FB65CE8: OK
```

`FAILED` is the expected result: the ROM was written, and it differs from the original. The header's checksum remains
valid because the monster data lies beyond the megabyte that it covers. The Were Hare now starts with 18 HP. It also has
18 MP, and healing restores a percentage of 18, up to 18, because the code reads `maxHP` for all of these. The page of
each system describes such effects field by field, in this case [MONSTERS.md](MONSTERS.md#changing-a-monster).

Every later run of `./configure` regenerates the files from the ROM and then applies the kept changes. The following
rules protect your work:

- **A text change is applied exactly or not at all.** If the generated file is the one that the change was made against,
  each hunk must match at its recorded line. If a newer version of the tools or definitions has altered the generated
  file, a hunk is placed only where its context occurs exactly once after the previous hunk, or where its lines occur
  exactly once in the record that they came from. The extraction reports each hunk placed this way, and does not confuse
  it with another record that contains the same lines. If a hunk cannot be placed, `./configure` stops, names the patch,
  and leaves it unchanged ([below](#when-a-kept-change-no-longer-fits)).
- **An image or a sound is applied** only if the newly extracted file is the one identified by its `.base` file.
  Otherwise `./configure` stops and names it.
- **Unsaved edits stop `./configure`** before the extraction can overwrite them. Save them with `save`, or discard them
  with `python3 tools/asset_patches.py restore FILE`.
- **Songs and binary pieces cannot be saved as kept changes.** `save --all` skips them without a message. `./configure`
  does find them: if you have edited one, it stops instead of overwriting the file, and names it. Move the file to a
  folder of your own outside `assets/`. For a song, enter its new path in `assets/audio/songs.seqbank.s` and save the
  change to that file ([AUDIO.md](AUDIO.md#changing-the-audio)).
- **To remove a kept change,** delete it from `asset_patches/` and run `python3 tools/asset_patches.py restore FILE`,
  which restores the original file.
- **A change added to `asset_patches/` from elsewhere,** by `git pull` or from a backup, is applied by the next
  `./configure`. Until then, `save` does not replace it with your own edit of the same file, and explains how to combine
  the two.

`python3 tools/asset_patches.py check` tests whether every kept change still applies, without writing anything, and
`list` lists them. To reproduce a changed ROM elsewhere, you need the same version of the repository, your ROM and your
`asset_patches/` folder. If you also edited files that git tracks, such as the C source, the headers or
`symbol_addrs.txt`, you need those changes too, as a commit or a diff. The repository itself contains no kept changes.

This procedure applies to files extracted from the original game. New C files, and images that do not replace an
original one, belong in `src/mods/`, which the extraction does not touch: [NEW_FILES.md](NEW_FILES.md).

### After an update of this repository

[Updating](BUILDING.md#updating) gives the complete steps for moving to a newer version. This section describes what
happens to your kept changes.

A later version of this repository may rename or move a file, move a record to another file, or reorder a table. Kept
changes follow automatically. A change saved with Snapshot 28 or later stores the identity of its file and, for text,
identifies the records it changes by their position in the original ROM. For an older one, the tool finds the file by
its former path. The next `./configure` applies every kept change to the current location of its file.

If a file that contains an unsaved edit has moved in the new version, `./configure` stops and names it. Run
`python3 tools/asset_patches.py migrate` to see what would be done, then `migrate --write` to do it. This saves the
edits as kept changes and removes the earlier version's files from `assets/`. The next `./configure` can refuse an edit
that was saved in this way if the new version generates a different text for that file, and you then have to make the
edit again. It is therefore safer to save your edits before you update. Songs and binary pieces cannot be saved this
way. For a song that you changed, `./configure` stops and tells you where to put the file. Then run `./configure` again.
A binary piece that you changed is left at its old path without a message, and the build reads the original one at the
new path. [A copy with your own changes from before Snapshot
28](BUILDING.md#a-copy-with-your-own-changes-from-before-snapshot-28) explains how to find the new path.

`migrate --write` also rewrites kept changes from an earlier version in the current format, at the files' current paths,
and leaves copies of the old ones in `asset_patches.before/`. This does not change the ROM that you build, and it is
optional: `./configure` applies changes kept by version 1.0 and later without it. If `migrate --write` is interrupted,
every command reports this until you run it again. It then resumes from that copy.

`./configure` applies a kept change only if it can determine exactly where the change belongs. Otherwise it stops and
leaves the change as you saved it. This happens, for example, in the following cases:

- **A line that the change replaces is now generated differently,** for example with a name in place of a number.
- **The lines of the change occur in more than one place.** A map's display lists and an animation's keyframes, for
  example, contain many identical lines. A change saved with Snapshot 28 (the current version 1.0) or later names the
  record that it belongs to, which usually identifies the right place. A change saved with Snapshot 27 or earlier does
  not name its record. This includes the first version 1.0, which was published on 18 December 2026 and replaced the
  next day.

In both cases, follow [When a kept change no longer fits](#when-a-kept-change-no-longer-fits).

### When a kept change no longer fits

A later version of this repository may write a generated line differently, with a name where a number stood, for
example. A text change kept against the older line then stops `./configure`, which names the patch and, where the hunk
stands in a record, the record and the file that has it now. Nothing is lost by that: the patch stays in
`asset_patches/` as you saved it, and it is the record of your change, the original's lines marked `-` and yours marked
`+`. The game's data is the same as before, so the change can be made again:

1. Move the patch that `./configure` names to a folder of your own, outside `asset_patches/`.
2. Run `./configure` again. It writes the files without the change. If it names another patch, move that one too.
3. Make each change in the file that has its record now, from the patch's lines. Its numbers still hold: where the new
   file has a name, you may write the old number or the name. The compiler sees the same value, and the headers that
   define the names say which number each one is.
4. Keep the change with `save FILE`, and build.

The new ROM is then the one the change gave before, byte for byte, if nothing else in your version is different. If you
still have the old ROM, compare the two (`sha1sum`). An image or a sound needs none of this as long as the original's
picture or sound is the same: its `.base` file names what it replaces by its content, not by the text around it.

## A picture of another size

An image's dimensions are recorded in two places: in the PNG, and in the display list, record or code that loads it. The
game does not compare them. If only the PNG changes, the game draws skewed rows or part of the next image in memory.
`ninja` therefore checks both before it writes the ROM (`tools/check_images.py`), and stops if a load does not match:

```
FAIL check_images: assets/actors/monsters/were_hare/tex_080.rgba16.png (gMonSet0Tex_080 in the C) is 16 x 16, RGBA 16-bit,
32 bytes a row: the display list gMonSet0Mon00DL_05 (assets/actors/monsters/were_hare/dl_05.gfx.inc.c) loads it in rows of 16 bytes
```

To give a picture another size:

1. Find everything that loads it with `.venv/bin/python3 tools/asset_index.py uses FILE`. Every display list, record and
   function in the output must be changed as well.
2. Change the PNG. The texture memory of the console holds 4 KB, and 2 KB beside a palette, so a larger picture may need
   a smaller format or several loads. A side whose texture repeats or mirrors must be a power of two.
3. **In a display list,** change the load. This is the one for that 8 x 8 picture made 16 x 16:

   ```c
   gsDPLoadTextureTile(gMonSet0Tex_080, G_IM_FMT_RGBA, G_IM_SIZ_16b, 8, 0, 0, 0, 7, 7, 0, ..., 3, 3, ...)      /* before */
   gsDPLoadTextureTile(gMonSet0Tex_080, G_IM_FMT_RGBA, G_IM_SIZ_16b, 16, 0, 0, 0, 15, 15, 0, ..., 4, 4, ...)   /* after */
   ```

   The numbers are the width, then the corners of the part to load (its last column and row), and after the two wrap
   modes the masks: the power of two at which the texture repeats (2^3 is 8, 2^4 is 16). The vertices' texture
   coordinates count texels, so a surface that showed the whole picture now shows a quarter of the larger one: double
   the coordinates of the vertices it is drawn with, in the model's `vtx_` files.
4. **In a record** (a sprite's or a menu piece's width and height) or **in the game's C,** change the numbers there.
5. Keep both files (`save --all`) and build.

The check covers the loads whose size is stated in a display list, in a record or in the C. It cannot check a size that
the game calculates while running. In two cases it prints a warning and continues: when an image has grown and nothing
loads its new rows, and when a display list of the original reads past its own image into one that you have changed,
because part of your image then appears there too. Ten loads in the original, of eight images, do not match their
images. They are listed with their reasons in `tools/asset_constraints.tsv`, and the check accepts them. To accept an
intentional mismatch of your own, run `.venv/bin/python3 tools/asset_catalogue.py accept`.

## What else a change affects

Data in one system often affects another. An enemy's size determines the distance from which it attacks, a room's camera
determines which trees are solid, and the movement in a walking animation determines how far a character travels. The
build does not check that such values agree. The pages below describe, field by field, what a change affects, what it
leaves unchanged, and what must be changed with it. These descriptions come from the code and from counts over the data.
Where a change was also tested in a build, the page says so.

| To change | The records | What it affects |
|---|---|---|
| a monster or a boss, its moves, its animations; to add or move one | `actors/monsters/`, `actors/bosses/` | [MONSTERS.md](MONSTERS.md#changing-a-monster) |
| a spell, its look; to add one | `battle/spells/`, `battle/effects/` | [SPELLS.md](SPELLS.md#changing-a-spell); its colours: [EFFECTS.md](EFFECTS.md#changing-the-effects) |
| a room: its floors, walls, models, doors, chests, signs, spirits; to add one | `world/maps/<nn>_<name>/`, and main's tables in `src/` | [MAPS.md](MAPS.md#changing-a-map) |
| the colours or the shape of a model: a monster, a person, a spell | its `vtx_` and `dl_` files | [MODELS.md](MODELS.md) |
| the fights of a room | `world/maps/<nn>_<name>/` | [MAPS.md](MAPS.md#what-each-field-of-the-encounter-records-affects) |
| a room's cameras and light | `world/maps/<nn>_<name>/` | [VIEW.md](VIEW.md#changing-the-view) |
| a person, what they say | the maps' NPC records, `actors/people/`, `text/` | [NPCS.md](NPCS.md#changing-an-npc) |
| Brian: his animations, size and speed | `actors/brian/`, `src/` | [PLAYER.md](PLAYER.md#changing-brian), [MOVEMENT.md](MOVEMENT.md#changing-movement-and-collision) |
| an item, the size of the inventory, a window, a menu page | `interface/`, `src/` | [INTERFACE.md](INTERFACE.md#changing-the-interface) |
| what a save holds | `src/interface/save_format.h` | [SAVE.md](SAVE.md#to-save-more) |
| the intro, the ending, the epilogue, the staff credits | `cutscenes/`, `src/cutscenes/` | [PRESENTATION.md](PRESENTATION.md#changing-a-scene) |
| a sound or a song | `audio/` | [AUDIO.md](AUDIO.md#changing-the-audio) |
| the rules of a battle | `src/` | [BATTLE.md](BATTLE.md#changing-the-battle) |

<a id="kept-changes-hold-lines-of-the-original-games-data"></a>

## Before you share your changes

Kept changes contain parts of the original game's data. A kept change is a diff of generated text, an image or a sound,
all of which come from your ROM. The context lines of a patch, and the lines it replaces, are the original game's
records, and a kept image is the complete image. If you share them, you share that data. A kept sound is the WAV you
saved: the game's sample if you edited it, or your own recording if you replaced it.

## How the records are written

A *records file* (`*.records.inc.c` and its variants) is generated C source. It contains the game's records as
initialised arrays of the types declared in the headers, under the conventions below.

Records that contain text in the dialogue font's encoding are in `*.textrecords.inc.c` files
(`tools/splat_ext/textrecords.py`). Each text is in the `.strings.txt` file of the same folder, under a line `@NAME`.
The C file initialises the array with the macro `NAME_TEXT`, which `tools/text_build.py` generates from the text at
build time (`build/include/strings/<name>.h`). A text may change length: the arrays after it move, and the linker
updates every pointer to them.

- Each record is a C array of its type, in ROM order, or a single value where the game has one. A record of a structure
  type is written one element a line, with the field names, in the rows' order, in a comment over it; an angle's name
  has its unit beside it (`angle (radians)`, `yrot (degrees)`), since the game holds some in radians and others in
  degrees. Words are written eight a line, bytes sixteen, and the lists that other records enter at places inside them
  up to twenty. A name string is bytes: the monsters' and spells' names are in the HUD font's encoding
  ([TEXT.md](TEXT.md) gives them as the game spells them).
- A pointer is the name of the record it leads to, so it follows a change of layout: a record of the file, of the
  segment, or one the project gives a size in `symbol_addrs.txt` outside it (`NAME`, or `&NAME[k]` on one of its
  elements: the HUD's `gItemIconGreyGfx` loads `&gInventoryPalette[256]`). A `void*` field names a record of any type
  (`HudImage.image`, a CI4 or CI8 texture); any other pointer names a record of its own type. Between two records only
  the compiler's pad may lie: up to 3 zero bytes before a 4-byte record, up to 7 before an 8-byte one (`Gfx`, `Vtx`,
  `u64`). A display list's address the writer cannot name stops the extraction.

  A count that the game's code uses as an array's length is written `ARRAY_COUNT(that array)`, so it follows the array.
  Where the array stands in another file (a room's placed models, some animations' parts), its length is in its header,
  and that is the number to change with its rows: the compiler stops ("Too many initial values") on a row more than the
  header says, and fills up with zeros where there are fewer. (The sixteen animations whose parts are raw data, since
  nothing plays them, keep a number.) Floats are the shortest decimals that give the same bits.
- **A number that stands for something is written as its name:** a map, an item, a spell, a monster or a boss by its id
  (`ITEM_FRESH_BREAD`, `src/interface/item_ids.h`), a kind or a set of flag bits by the names the code tests
  (`NPC_TALK_ITEM`, `DOOR_THROUGH | DOOR_NEEDS_ITEM`). To the compiler a name and its number are the same, so an edit
  may use either.
- **`tools/record_columns.tsv` says what every whole number is,** field by field, for every record type: a quantity, a
  yes or no, the number of a row in a table, a name, a set of bits, something another field decides, or a field that no
  code reads. Its notes say what else there is to know: the fields that are read only where another says so, and may
  hold a number all the same (a spell's `homing`, where it does not fly), and the few values that stay numbers although
  their field has names, with the reason. Sounds are numbers too, since only those that code plays have names;
  [AUDIO.md](AUDIO.md) lists them all. To find the table whose row a number is, search `assets/`, `src/` and `include/`
  for its name and a `[`. The extraction stops on a field or a value that the table does not cover. (The two sound banks
  are the SDK's own records and keep its names: `tools/splat_ext/audiobank.py`.)
- **A comment before a row is the row's number,** wherever other records name the row by it: a face its three vertices,
  a door its model, a room its light, a look its colour. Where the number is an id, the comment is the id
  (`/* ITEM_HONEY_BREAD */`). These numbers are positions. A row put in before others moves them, and whatever names
  them by number has to be changed by hand; a row added at the end moves none.
- A list that other records enter at places inside it is written a run a line, each with its place: a map's tile lists,
  which its tile offsets point into, and a room's wall indices. The tile offsets themselves are written as the map's
  rows of tiles.
- **A field named `unk...`** is one whose purpose is unknown. In an extracted record, the name states that no game code
  was found to read the field. It does not state that the field is padding or that it had no purpose when the game was
  made. Most of these fields are 0 in every record, but some are not: five spells set `SpellDef.unk3E`
  ([SPELLS.md](SPELLS.md)), 89 of the 538 doors set `MapDoor.unk1C`, which on 67 of them repeats the number of the
  door's model, every entrance stores one of two pairs of values in `MapEntrance.unkC`, and `unk40[3]` in a map's header
  equals the number of its submaps. The comment beside such a field in the headers gives the values found and anything
  else that is known about it. A field that no comment covers, neither its own nor that of a field before it, occupies
  only the space that alignment would leave between its neighbours anyway. Keep the original values when you edit a
  record, and do not reuse these fields without checking the code.
- **Raw data.** Bytes that the game's C code is not known to read as any type are declared `RawWord` or `RawByte`
  (`include/raw_data.h`): no type is claimed for them. A raw word that is the address of a named record is written as
  that name, so it still follows a layout change. Bytes that nothing reaches at all (end-of-list commands after a
  texture, alignment padding) are binary pieces.
- **Inferred lengths.** No field or constant states how long some tables are (a monster set's base records, its table of
  animation tables and its name table, a model's animation table and display-list table, and their like in the other
  families). Each is typed over the range the game's code is shown to index (the largest index used, plus one). That
  length is an inference, not a fact read from the data, and the comment over each such table starts "inferred length".
  What follows a table's inferred end is declared raw.
- **The boss files' records are all typed**: no record is raw, the two animations of one boss that the game's code does
  not play (Beigis' entries 7 and 8) are typed like the rest, and no table's length is marked as inferred.

### How the build arranges them

This half is for whoever changes the extraction or the configuration. An edit of the data does not need it.

- **The spell bank** is read whole to `gEffectsBlock` (0x800C0000) by `InitGraphics` and stays resident. It is packed on
  8-byte boundaries, so its C units are runs of records between two images or raw pieces rather than one per list.
- **Data in its code's unit.** IDO starts and pads every unit's sections on 16 bytes. Where the original compiled data
  into one unit with its code, records on 4- and 8-byte boundaries can be no unit of their own, and a function's statics
  stay in its unit after them: the Controller Pak manager is the case. Its records file is written as any other, but
  `src/interface/pak_menu/pak_menu.c` includes it before its functions (the yaml's `include_in`), so the records are
  that unit's .data in the original's order and `PakMenu_DrawText`'s font and spacing, its statics, follow them. The
  yaml gives the C file's own `.data` line, then the records unit at the same address; configure.py builds no object of
  the records file (its first line says it is included).

  The resident bank's HUD is the same case without code: every image from the HUD font's first palette on lies 8 bytes
  past a 16-byte boundary, so the HUD's records (0x803A86F8) can start no unit; one records unit runs from the font, the
  last image on a 16-byte boundary, to the item records (`assets/interface/hud/hud_data.records.inc.c`).

  A records file can also stand in the middle of a C file's data, where the original's art lies among the file's own
  definitions on 4- and 8-byte boundaries (main's effects' art in `map_tables.c` and `spirits.c`). The C file includes
  it where that data stands, and the yaml gives, after the records unit, a `cdata` line at the address where the file's
  own definitions resume. (`tools/splat_ext/cdata.py` ends the records unit's range there; it links nothing and writes
  nothing.) The records are declared in that C file's header (`src/actors/npc_enemy_tables.h`, `src/world/map_tables.h`,
  `src/world/spirits.h`), which the records writer reads too (`DECL_HEADERS`, `tools/splat_ext/anim.py`). A header that
  gains or loses declarations needs `python3 tools/bss_order.py fix`.
- **PNG-backed arrays.** An image or a palette among such records is written `TYPE NAME[] = NAME_PNG;   /* FILE */`
  (TYPE the element type its readers use: `u8` an image, `u16` a palette, `u32` the Controller Pak manager's glyph
  sheet; a wider TYPE also sets the array's alignment, and so where it lands when what comes before it changes size:
  `u64` an array the original keeps on 8 bytes, as zeldaret/oot declares textures, `u32` art the original keeps on 4
  (the flames'); `TYPE NAME[][N]` a set of frames the code indexes as rows of N, its picture the frames one under
  another): its bytes are the PNG beside the file, which `tools/png_arrays.py` converts at build time into
  `build/include/png/<name>.h` with the converter the build's other images go through.

  The picture is the source, kept as any image is (above). A picture of another size gives the array another size: the
  records after it move and every pointer to them follows; a record that states the picture's size (a sprite's width and
  height) is changed with it. The yaml's `images` list gives each array's kind (`ci4`, `ci8`, `i8`, `rgba16` or `tlut`),
  PNG, size and, for a colour-indexed one, the palette its PNG shows (a copy for viewing: colours change in the
  palette's own PNG). `tools/test_png_arrays.py` checks the build step, its wiring and its stops.

## How the original stored its graphics

This section is for whoever wants to account for every byte of the ROM. A change to the game does not need it: a new or
a moved item needs none of the words described here ("For a modification", below).

What the bytes show and what is inferred about how they were made are kept apart here, and the catalogue uses the same
words. The figures were counted over the original ROM as the ROM walk read it
([METHODOLOGY.md](METHODOLOGY.md#how-the-data-was-found)).

**The end-command words (what the bytes show).** An *end-command word* is 8 bytes equal to `gsSPEndDisplayList()` (B8 00
00 00 00 00 00 00) stored between two items, outside any display list.
- Of the 4,516 8-aligned words with that value, 552 are end-command words, and none of them has a valid command before
  it. The other 3,964 end display lists:
  - 3,907 that the walk had reached at the census (3,910 since it reads the spell bank's lists that no table names);
  - 49 written in C;
  - 8 in bytes it had not reached then, whose commands decode back to an item boundary. One is segment 1's
    `gSegment1Raw_002F8`, a quad list no table names. Three are in bytes of the spell bank that are raw records since,
    read by their structure: a mesh of six quads no table names (a six-sided tube), its 24 vertices and the list that
    draws them, and an effect model no table names, its quad's list and a list of render modes
    ([EFFECTS.md](EFFECTS.md)). Four are short lists in the credits overlay's data.
- Where they stand: after a stored item, its zero bytes to the next 8-byte boundary and, for a 16-colour palette kept in
  a 256-colour table, that table's zero tail; then the next stored item. None closes a block: the last item before
  collision, vertex or record data has none after it, but for one (below).
- By family:
  - main's interface block 108 (after each sheet block, the palettes and the window art; INTERFACE.md);
  - the title, intro and credits overlays and the staff credits' scenes (`event_blob_b`) 172 (after each image and each
    palette's table);
  - the monster sets 170 and the NPC files 41 (between groups of textures);
  - the outdoor maps 40 (after the textures the geometry lists use, a group with none inside it, then around each prop's
    texture, palette and raw item);
  - the spell bank 17; two in map_29; one each in `interiors_common` and the held objects;
  - none in the boss files, Brian's and Shannon's models, the skies, the item icons, the region blocks, `field_shared`,
    `gameplay_common`, the resident bank or the Controller Pak menu: there, and inside a group, an item starts where the
    one before ends (2,791 catalogued assets do).
- Exceptions to the pattern above, by name: the texture groups of map_29 and monsters_4 open with one, after their
  records; `interiors_common`'s one is after its first 27 textures, directly before a 0x800-byte raw item, and there is
  none around its 0x1000-byte raw item or the textures after it; the credits overlay's `gEpilogueSpritesEnd` stands
  between two records, the sprite records and the scene data.
- Readers: no list the readers walk, and no list in C, reaches one; no code in main or the overlays forms the address of
  one (`lui` with `addiu`, `ori`, a load or a store); a word elsewhere that equals one's link address names another
  block linked there (six of main's `gMapPageStrips` words, the Map page images'). The only loads that cover any are the
  views of ten menu-sheet kinds no code draws (23 words) and material 33's (`gSpellBankRaw_15BB0`; no effect model names
  material 33, a search of their materials): they read them as texels. So the words are *unreferenced*: no list, code
  site or pointer word the searches cover reaches one.
- Quest 64 (the USA ROM): of 560 runs of catalogued images both ROMs hold, 557 are followed the same way, a word or not,
  at their counterpart (the occurrence whose preceding bytes match longest). Of the other three, one is an 8-byte run
  whose counterpart cannot be told apart. Two follow the games' own differences. After the intro's cursor palette
  Eltale's overlay has its read-only data, where Quest 64 has a word and more stored items. The epilogue's painting is
  followed in Eltale by a word and its own narration image, in Quest 64 by its next palette. The words are Quest 64's
  convention as much as Eltale's.

**How they were made (inferred).** The likeliest reading is that the developer's asset converter wrote each group of
stored items as display-list data (an array of 64-bit words) and ended the group with `gsSPEndDisplayList()`, as a
source file of display-list data ends; the game never executes such a group. What supports it: the value is exactly that
command. Every word is 8-aligned, with zero bytes before it to the boundary, as an array of 64-bit words is laid out. It
follows images, palettes, a palette's full 256-colour table and other data alike (the staff credits' camera paths), so
it marks the end of a stored group, not a kind of data. And Quest 64's data has it in the same places. What does not
settle it: no source file or tool of the developer is known, and nothing the game reads explains why some groups end
with one and others not (a map's geometry textures form one group; the boss files have none).

**Stored items nothing reads.**
- Of the 26 CI8 map textures, 24 follow a 256-colour RGBA16 palette no list loads, 0x200 bytes (map_00's three are
  before `gMap00Tex_02`, `_03` and `_04`): by its place and content, the palette the texture was converted with.
  `gMap01Tex_09` follows 0x1F0 bytes like them, after `gMap01Tex_08`, whose loads read all its 0x400 bytes; map_29's
  lava texture follows none (its lists load `gLavaPalette`). The maps' lists load `gMapPalette` instead, the palette
  FadeMapPalette fades between the day palettes (`day_palettes`, 0xD86170), so a stored palette changes nothing on
  screen. On the colours its texture uses, it is day palette 0, or within one step, in maps 8, 9 and 11, and differs
  elsewhere (in map 12 on 14 of 30 colours; `gMap05Tex_51`'s by up to 24 five-bit steps). They are *unreferenced*: no
  list, palette load or code constant names them, and each of the 12 words elsewhere that equal one's address (ten in
  other maps' lists, one in `interiors_common`'s, `gMapTable[31]`'s in main) names another block linked there.
- Three 32 x 32 RGBA16 images no list loads, by their content: a tree canopy in map_01 (+0x2DE90) and in map_06
  (+0x21B60), each after the first prop's palette, and a brick wall in map_03 (+0x20AC0), before `gMap03Tex_32`'s
  palette. Quest 64's maps hold them at the same offsets, and no texture load of either game names them. They stay
  binary pieces: nothing loads them, so nothing proves their format.
- The ten menu-sheet kinds with 8 stored bytes (2, 3, 8, 9, 31, 52, 53, 62, 64, 65): `DrawMenuSprite` draws only the
  kinds its callers name and the sliders' three, the numbers only kinds 10 to 19 and 72 to 81, and `gMenuDigitTextures`
  is read nowhere else, so these kinds are *demonstrably unused*: every reader is enumerated and none reaches them.

**For a modification.** No list, code site or pointer word the searches cover reaches an end-command word, so a new or
moved item needs none. Only the views of the menu kinds no code draws, and material 33's, read some as texels; the
catalogue keeps a hash of those bytes ([CATALOGUE.md](CATALOGUE.md)).

## Limits

- **Room.** A changed file must still fit the RAM it is loaded into, and the linker refuses a build where it does not. A
  boss file must end at or before the depth buffer (`gDepthBuffer`), and a monster set at or below `gShannonActorData`
  (0x802A0000). A map must end before the ending's data (`gEventBlob`). A Map page file must lie at or above
  `gEventBlob` and end at or below field_shared's RAM (`gFieldSharedBuffer`). The spell bank must end at or below
  0x80100000, and main's own RAM before the spell bank.

  The maps' shared blocks (`gameplay_common`, `interiors_common`, `field_shared`, the six region blocks) are built from
  typed sources: a region block must end below 0x80200000 and field_shared below the region block; gameplay_common and
  interiors_common move the maps linked at their end, each of which must still end before `gEventBlob`
  ([MAPS.md](MAPS.md)).

  A sky's textures must fit LoadMap's fixed 0x4000-byte read, and its four palettes the 0x800-byte one. The lists in
  segment 1 that draw the skies load the texture buffer at fixed offsets, and skies share them (skies 0-1, skies 3-7).
  So a sky's last texture can change size with its list's load, an earlier one only with every load after it; and a
  shape change in a shared list changes every sky that uses it. The link asserts that a sky is no longer than the two
  reads (0x4800 bytes); LoadMap reads the full 0x4000 even after a shorter sky, so it loads the next file's first bytes
  as well (the next sky's, or after sky 7 the Controller Pak manager's), which no list draws. Each family's page gives
  its own bounds.
- **ROM size.** A grown file moves everything after it, and the ROM grows past 16 MiB (by the net change; the fill at
  the end is not trimmed). Emulators (ares, Project64) run it; real hardware and flash cartridges have not been tried.
- **What was tested.** For the monster sets, in one field area: a fight against a monster stored after a size change,
  with its animations and AI options exercised, and changes to one monster's animation keys and another's `modelScale`.
  For the boss files: one boss (Guilty), with a size change inside his file and an added animation key, through his
  speech and fight. The other families' pages list theirs. In an emulator and on Project64; every other path is untested
  in a changed build.
- **The HUD's names** are bytes in the generated records, not source text: change one with the bytes the HUD font's
  codec gives ([TEXT.md](TEXT.md)).
