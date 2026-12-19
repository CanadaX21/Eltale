# The game's data: what the build writes, and how to change it

[Documentation](README.md) · Data and tools

Most of the game's data is typed source. `./configure` writes it from your ROM into `assets/`, as C files, source text
and images, and `ninja` compiles it like the C in `src/`. The ROM that comes out is byte-identical to the original, and
every record can be read and changed as C. This page covers what applies to every family of data: what is written where,
how to change a file and keep the change, and what else a change affects. Each family's own page has its format and its
limits.

**Where to find the rest.** [ADDING_CONTENT.md](ADDING_CONTENT.md) follows one addition across the game's systems, and
[NEW_FILES.md](NEW_FILES.md) says how to add files that the game does not have. [CATALOGUE.md](CATALOGUE.md) is the list
of it all for programs.

**On this page:** [What ./configure writes](#what-configure-writes) · [Changing a file, and keeping the
change](#changing-a-file-and-keeping-the-change) · [What else a change affects](#what-else-a-change-affects) · [Kept
changes hold lines of the original game's data](#kept-changes-hold-lines-of-the-original-games-data) · [How the records
are written](#how-the-records-are-written) · [How the original stored its
graphics](#how-the-original-stored-its-graphics) · [Limits](#limits)

## What `./configure` writes

| Family | Folder in `assets/` | Files | Its page |
|---|---|---|---|
| the 8 boss files | `boss_<name>/` | `records.anim.inc.c`: the animation records (each part's keyframes, each animation's part table, the display-list table and the animation table); `dl_<n>.gfx.inc.c` display lists; `vtx_<n>.vtx.inc.c` vertices; the textures as `.png` | below |
| the 6 monster sets (67 monsters) | `monsters_<n>/` | `anims_<nn>.anim.inc.c`: one model's animation records each; `monster_data.records.inc.c`: the monsters' AI options and base data with their stats, the set's tables and its names; display lists, vertices, textures (517 RGBA16, 3 I4); `raw_*.bin`, `pad_*.bin`: bytes kept as they are | below; what the records say: [MONSTERS.md](MONSTERS.md) |
| the 36 maps | `map_<nn>/` | each map's records, display lists, vertices and textures | [MAPS.md](MAPS.md) |
| the NPC files | `npc_blob_<n>/`, `npc_held_objects/`, `shannon_actor/` | animation records, display lists, vertices, textures; each file's name pool as source text (`names.npcnames.txt`) | [NPCS.md](NPCS.md) |
| Brian | `brian_model/`, `brian_anim_<nn>/` | the model's display lists, vertices and textures; his 30 animation files | [PLAYER.md](PLAYER.md) |
| the spell bank | `spell_bank/` | the records as typed C (`*.spellrecords.inc.c`); I8 and I4 textures; CI8 textures with the palette their material names (`ci8tex`); raw pieces | below; what the records say: [SPELLS.md](SPELLS.md) |
| the dialogue bank | `dialogue_bank/` | the NPCs' and the signs' strings as source text (`npc.dialogue.txt`, `signs.dialogue.txt`) | [TEXT.md](TEXT.md) |
| the maps' day palettes | `day_palettes/`, `rotating_palette/` | the three palettes that the maps' 8-bit textures fade between through the day, and one that the game turns a step each frame and draws nothing with (`pal_<n>.tlut.rgba16.png`) | [VIEW.md](VIEW.md#lights-fog-the-sky-and-the-time-of-day) |
| the font | `font/` | the dialogue font's sheet (`font_sheet.ci4.png`) and the text palettes | [TEXT.md](TEXT.md) |
| the title overlay | `title_overlay/` | its images (`*.ci8.png`, `*.ci4.png`) and palettes (`*.tlut.rgba16.png`); the prompts' texts as one C unit (`title_texts.textrecords.inc.c`) with its texts as source text (`title_texts.strings.txt`); the end-command words between stored items and the unread rest of tables as `.bin` | [PRESENTATION.md](PRESENTATION.md) |
| the splash and intro overlay | `intro_overlay/` | its images (`*.ci8.png`, `*.ci4.png`) and palettes (`*.tlut.rgba16.png`); the end-command words between stored items, the padding and the unread rest of each 16-colour palette's table as binary pieces (`*.bin`) | [PRESENTATION.md](PRESENTATION.md) |
| the ending's data | `event_blob_a/` | its texts, NPC records, text pages and scenes as one C unit (`ending.textrecords.inc.c`) with its texts as source text (`ending.strings.txt`) | [PRESENTATION.md](PRESENTATION.md) |
| the staff credits | `event_blob_b/` | the camera paths (`paths.records.inc.c`), the image lists and the scenes (`lists.records.inc.c`), the credit images and their palettes | [PRESENTATION.md](PRESENTATION.md) |
| the epilogue | (`assets/` itself) | the 2D scene's tables (`epilogue_tables.records.inc.c`), the painting, its two palettes, the narration and its palette (`epilogue_*.png`) | [PRESENTATION.md](PRESENTATION.md) |
| main's interface data | (`assets/` itself) | the message window's, the menu sheet's, the background's and the gauges' images and palettes (`ui_*.png`); the save pages' texts and tables as one C unit (`save_menu.textrecords.inc.c`) with its texts as source text (`save_menu.strings.txt`) | [INTERFACE.md](INTERFACE.md) |
| the resident bank's interface part | (`assets/` itself) | the HUD's images and palettes (`hud_*.png`); the item records, names and descriptions as one C unit (`items.textrecords.inc.c`) with its texts as source text (`items.strings.txt`) | [INTERFACE.md](INTERFACE.md) |
| the item icons | `item_icons/` | the 32 icon slots and their two palettes | [INTERFACE.md](INTERFACE.md) |
| the Map page | `map_image_<n>/`, `map_card_jp_<n>/` | the six region maps and the four word cards: each a palette (`pal.tlut.rgba16.png`) and its CI8 image (`image.ci8.png`) | [INTERFACE.md](INTERFACE.md) |
| the Controller Pak manager's data | `pak_menu_module/` | `pak_menu_data.textrecords.inc.c`, which `src/overlays/pak_menu/pak_menu.c` includes as its .data: the five sprite lists, the frame count and the two frame buffers' addresses, the font metrics; the six messages as source text (`pak_menu_data.strings.txt`); its 37 images and 17 palettes as PNG-backed arrays (`*.ci4.png`, `*.tlut.rgba16.png`; below) | [SAVE.md](SAVE.md) |
| the effects' art in main's data | `effects/` | the flames' palettes and frames, the map dust's palette and frames, the second dust's texture, the spirit sparkle's frames: PNGs of the records files `src/world/map_tables.c` and `src/world/spirits.c` include in their .data (`flame_art`, `map_dust_art`, `dust2_art`, `sparkle_art`) | [EFFECTS.md](EFFECTS.md) |
| the opening speech | (`assets/` itself) | `opening_speech.textrecords.inc.c`, which `src/actors/npc_enemy_tables.c` includes in its .data, its text as source text (`opening_speech.strings.txt`) | [TEXT.md](TEXT.md) |
| the sound banks, their samples and the songs | `audio/` | `music_bank.audiobank.inc.c`, `sfx_bank.audiobank.inc.c`: the two bank files' records as typed C, each wavetable naming its sample; `music_samples.samplebank.s`, `sfx_samples.samplebank.s`: the two sample tables, each sample an `.incbin` of the build's encoding of its PCM file `samples/music/sample_NN.wav` or `samples/sfx/sample_NN.wav` (75 WAV files; `tools/vadpcm.py`); `songs.seqbank.s`: the sequence bank, each of the 44 songs an `.incbin` of `songs/song_NN.cmf` | [AUDIO.md](AUDIO.md) |

Every image and palette above is in the asset catalogue a build can write, with an identity that does not change, its
uses by the game's lists, code and tables, and the checks that hold its definition to those loads:
[CATALOGUE.md](CATALOGUE.md). The catalogue also holds the records a tool reads the families above through: the root
tables, every block with where the build put it, and the layouts of the records the tables lead to
([CATALOGUE.md](CATALOGUE.md), "Records").

Every record is a symbol in `symbol_addrs.txt`, declared with its C type in its family's header (`include/boss_files.h`,
`monster_sets.h`, `maps.h`, `npcs.h`, `brian.h`, `spell_bank.h`, `interface_data.h`); the images' and raw pieces' names
are in `undefined_syms.jp.txt`. The names are structural: by file, set, map or model and index
(`gMonSet0Mon10Anim0Part00Keys`, `gMonSet0BaseData`).

**What stays binary pieces of the ROM** is content that nothing in the game reads, the end-command words between stored
items, padding, and the SDK's code and data. `python3 tools/check_raw_pieces.py` accounts for every one of them from
your ROM's bytes: zeros and end-command words by themselves, the rest by `tools/raw_pieces.tsv`, which says what each
unread piece looks like and why it is not source. A piece with neither explanation fails the check, so content that the
game loads cannot stay binary unseen. `tools/asset_patches.py` does not keep an edit to a binary piece.

The records are written by this repository's own splat segment types (`tools/splat_ext/`, which splat loads through
`extensions_path` in `eltail.jp.yaml`). They take each record's layout and field names from the project's C types, which
`tools/c_layout.py` reads from the headers. So the headers are the one definition of these formats, for the build and
for the tools alike. A member's array size is a number or a name that an integer `#define` in the headers read gives
(`SpellDef.effects[STATUS_SLOT_COUNT]`). splat's own types write the display lists, vertices and textures, and each
texture is declared in the format the game draws it in.

## Changing a file, and keeping the change

`./configure` rewrites `assets/` from the ROM every time it runs, so an edit made there does not last on its own.
`tools/asset_patches.py` keeps it apart, under `asset_patches/` at the same path, and the extraction puts it back:

- **text** (records, display lists, vertex runs) is kept as a unified diff against the generated text, which is kept
  beside the file as `FILE.pristine`;
- **an image** is kept whole (an edited PNG; its size may change, with the display list that loads it), with a `.base`
  file that names the image it replaces;
- **a sound** (a sample's WAV file under `audio/samples/`) is kept whole the same way; its length may change, with the
  codebook and loop of the wavetables that play it ([AUDIO.md](AUDIO.md), "A sample");
- **source text** (the dialogue bank, the NPC files' name pools) is kept the same way, and the build encodes it.

1. Run `./configure` once, so that `assets/` exists.
2. Edit a generated file. For example monster 0's `modelScale` in `assets/monsters_0/monster_data.records.inc.c`
   (`0.07f`; `0.105f` makes it half as large again, and changes much more than its picture: below), a keyframe in
   `assets/boss_guilty/records.anim.inc.c`, a texture, or a line of dialogue in `assets/dialogue_bank/npc.dialogue.txt`.
3. Keep the change: `python3 tools/asset_patches.py save FILE` (or `save --all` for every edited file).
4. Build: `ninja`. It writes the changed ROM to `build/eltail.jp.z64` and then compares it with the original's SHA-1,
   which now fails (`build/eltail.jp.z64: FAILED`): that comparison is for the original build, and a changed ROM is
   expected to fail it. If `ninja` stops with any other error, the ROM in `build/` is not the changed one.
5. Fix the cartridge header's boot checksum: `python3 tools/n64crc.py build/eltail.jp.z64`. The console's boot code
   checksums the megabyte after it (ROM 0x1000 to 0x101000, main's code and data) and does not start the game when the
   two words at 0x10 disagree. A change that moves later data changes the references to it in main, so most size changes
   reach that range; the tool rewrites the two words only when they differ, and `--check` only compares them.

**One change from beginning to end.** The Were Hare, a monster of the Holy Plains, starts a fight with 9 HP. Its line in
`assets/monsters_0/monster_data.records.inc.c` begins so, and the comment above the table names the fields in their
order (`monsterType`, `monsterID`, `currHP`, `maxHP`, ...):

```c
    /* MONSTER0_WERE_HARE   */ { BODY_ON_GROUND, MONSTER0_WERE_HARE, 9, 9, 0, 0, 5, 1, ...
```

The second 9 is `maxHP`. Make it 18, then:

```
$ python3 tools/asset_patches.py save assets/monsters_0/monster_data.records.inc.c
assets/monsters_0/monster_data.records.inc.c: saved asset_patches/monsters_0/monster_data.records.inc.c.patch (+1 -1 lines)
$ ninja
(what it does, step by step)
build/eltail.jp.z64: FAILED
sha1sum: WARNING: 1 computed checksum did NOT match
(a check of the variables' order, in case that was the reason)
$ python3 tools/n64crc.py build/eltail.jp.z64
build/eltail.jp.z64: header checksum E13AE2DC 4FB65CE8: OK
```

`FAILED` is right here: the ROM is written, and it is no longer the original. The header's checksum still fits, because
the monsters lie beyond the megabyte that it covers. The Were Hare now starts with 18 HP. It also has 18 MP, and healing
on it counts from 18, since the code reads `maxHP` for all three: what else a field does is on the page of the thing it
belongs to, here [MONSTERS.md](MONSTERS.md#changing-a-monster).

At every later `./configure`, the generated files are written from the ROM again and the kept changes put back.

- **A text change applies exactly or not at all.** Made against this very generated text, each hunk must match at the
  line it names. Made against an earlier text (a newer version of the tools or the definitions changed the file), each
  hunk's context must occur exactly once after the previous hunk, and the extraction reports each hunk it placed so.
  Otherwise `./configure` stops and names the patch, and leaves it as it is:
  [below](#when-a-kept-change-no-longer-fits).
- **An image or a sound is put back** only when the freshly extracted one is the one its `.base` names; otherwise
  `./configure` stops and names it.
- **An edit not kept yet stops `./configure`** before the split would overwrite it: keep it with `save`, or drop it with
  `python3 tools/asset_patches.py restore FILE`.
- **To take a kept change back,** delete it under `asset_patches/` and run
  `python3 tools/asset_patches.py restore FILE`: the file is then the original's again.

`python3 tools/asset_patches.py check` applies every kept change in memory and reports; `list` lists them. A clean clone
of the repository, your ROM and your `asset_patches/` folder rebuild the same changed ROM. The repository ships no kept
changes: the original build uses none.

All of this is for files that the game has. A C file of your own, or a picture that takes no original one's place, goes
into a folder of its own and needs no keeping: [NEW_FILES.md](NEW_FILES.md).

### When a kept change no longer fits

A later version of this repository may write a generated file differently, with a name where a number stood, for
example. A text change kept against the older file then stops `./configure`. Nothing is lost by that: the patch stays in
`asset_patches/` as you saved it, and it is the record of your change, the original's lines marked `-` and yours marked
`+`. The game's data is the same as before, so the change can be made again:

1. Move the patch that `./configure` names to a folder of your own, outside `asset_patches/`.
2. Run `./configure` again. It writes the file without the change. If it names another patch, move that one too.
3. Make each change in the new file, from the patch's lines. Its numbers still hold: where the new file has a name, you
   may write the old number or the name. The compiler sees the same value, and the headers that define the names say
   which number each one is.
4. Keep the change with `save FILE`, and build.

The new ROM is then the one the change gave before, byte for byte, if nothing else in your version is different. If you
still have the old ROM, compare the two (`sha1sum`). An image or a sound needs none of this as long as the original's
picture or sound is the same: its `.base` file names what it replaces by its content, not by the text around it.

**A file can also get another name** in a later version. Its kept change then has no file to go to, and `./configure`
names it and stops. The changelog lists the old names and the new. Move a picture or a sound in `asset_patches/`, with
its `.base` file, to the new name. Make a text change again in the new file, as above: its lines may hold old names,
too.

## What else a change affects

The records describe one game, so a number in one family is often read by the code of another: an enemy's size sets the
distance from which it attacks, a room's camera decides which trees are solid, a step in an animation is a step over the
ground. Nothing in the build checks such agreements. Each page below says, field by field, what follows from a change,
what stays as it was, and what has to be changed with it. They were worked out from the code and counted from the data;
where one was also tried in a build, the page says so.

| To change | The records | What it affects |
|---|---|---|
| a monster or a boss, its moves, its animations; to add or move one | `monsters_<n>/`, `boss_<name>/`, `boss_data.records.inc.c` | [MONSTERS.md](MONSTERS.md#changing-a-monster) |
| a spell, its look; to add one | `spell_bank/` | [SPELLS.md](SPELLS.md#changing-a-spell); its colours: [EFFECTS.md](EFFECTS.md#changing-the-effects) |
| a room: its floors, walls, models, doors, chests, signs, spirits; to add one | `map_<nn>/`, and main's tables in `src/` | [MAPS.md](MAPS.md#changing-a-map) |
| the fights of a room | `map_<nn>/` | [MAPS.md](MAPS.md#what-each-field-of-a-rooms-fights-moves) |
| a room's cameras and light | `map_<nn>/` | [VIEW.md](VIEW.md#changing-the-view) |
| a person, what they say | the maps' NPC records, `npc_blob_<n>/`, `dialogue_bank/` | [NPCS.md](NPCS.md#changing-an-npc) |
| Brian: his animations, size and speed | `brian_anim_<nn>/`, `brian_model/`, `src/` | [PLAYER.md](PLAYER.md#changing-brian), [MOVEMENT.md](MOVEMENT.md#changing-movement-and-collision) |
| an item, the size of the inventory, a window, a menu page | `items.textrecords.inc.c`, `src/` | [INTERFACE.md](INTERFACE.md#changing-the-interface) |
| what a save holds | `include/save_format.h` | [SAVE.md](SAVE.md#to-save-more) |
| the intro, the ending, the epilogue, the staff credits | `event_blob_a/`, `event_blob_b/`, `epilogue_tables.records.inc.c`, the overlays | [PRESENTATION.md](PRESENTATION.md#changing-a-scene) |
| a sound or a song | `audio/` | [AUDIO.md](AUDIO.md#changing-the-audio) |
| the rules of a battle | `src/` | [BATTLE.md](BATTLE.md#changing-the-battle) |

## Kept changes hold lines of the original game's data

A kept change is a diff of generated text, an image or a sound, and all of them are written from your ROM. A patch's
context lines, and the lines it replaces, are the original game's records; a kept image is the whole picture. Sharing
them shares that data. A kept sound is the WAV you saved: the game's sample if you edited it, or your own recording if
you replaced it.

## How the records are written

A `textrecords` file (`tools/splat_ext/textrecords.py`) is a records file whose byte arrays are texts in the dialogue's
encoding: each text is in the `.strings.txt` file beside it, under its `@NAME`, and the C writes the array as
`NAME_TEXT`, which `tools/text_build.py` defines from that file at build time (`build/include/strings/<name>.h`). A text
may change length: the arrays after it move, and every pointer to one follows.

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
  (`ITEM_FRESH_BREAD`, `include/ids.h`), a kind or a set of flag bits by the names the code tests (`NPC_TALK_ITEM`,
  `DOOR_THROUGH | DOOR_NEEDS_ITEM`). To the compiler a name and its number are the same, so an edit may use either.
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
- **A field named `unk...`** is one whose use was not found: no code reads it. It is 0 in every record of the game, but
  for `SpellDef.unk3E`, which five spells set ([SPELLS.md](SPELLS.md)).
- **Raw data.** Bytes that nothing the game's C code is known to read as a type are declared `RawWord` or `RawByte`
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
  `src/overlays/pak_menu/pak_menu.c` includes it before its functions (the yaml's `include_in`), so the records are that
  unit's .data in the original's order and `PakMenu_DrawText`'s font and spacing, its statics, follow them. The yaml
  gives the C file's own `.data` line, then the records unit at the same address; configure.py builds no object of the
  records file (its first line says it is included).

  The resident bank's HUD is the same case without code: every image from the HUD font's first palette on lies 8 bytes
  past a 16-byte boundary, so the HUD's records (0x803A86F8) can start no unit; one records unit runs from the font, the
  last image on a 16-byte boundary, to the item records (`assets/hud_data.records.inc.c`).

  A records file can also stand in the middle of a C file's data, where the original's art lies among the file's own
  definitions on 4- and 8-byte boundaries (main's effects' art in `map_tables.c` and `spirits.c`). The C file includes
  it where that data stands, and the yaml gives, after the records unit, a `cdata` line at the address where the file's
  own definitions resume. (`tools/splat_ext/cdata.py` ends the records unit's range there; it links nothing and writes
  nothing.) A record only its own C file reads is declared in `include/included_data.h`, which only the records files
  include, so no other unit's IDO block numbers move (include/bss_order.h); a record other units read is declared once,
  in their header (`src/actors/npc_enemy_tables.h`, `src/world/map_tables.h`, `src/world/spirits.h`), which the records
  writer also reads (`DECL_HEADERS`, `tools/splat_ext/anim.py`). A header that gains or loses declarations needs
  `python3 tools/bss_order.py fix`.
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
