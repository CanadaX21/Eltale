# Typed assets: what `./configure` writes from your ROM, and how to change it

Most of the game's data is built from typed sources. `./configure` writes it from your ROM into `assets/`, as C files,
source text and images, and `ninja` compiles it like the C in `src/`. The ROM that comes out is byte-identical to the
original, and every typed record can be read and changed as C. This page covers what applies to every family. Each
family's own page has its format and its limits.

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
| the font | `font/` | the dialogue font's sheet (`font_sheet.ci4.png`) and the text palettes | [TEXT.md](TEXT.md) |
| the title overlay | `title_overlay/` | its images (`*.ci8.png`, `*.ci4.png`) and palettes (`*.tlut.rgba16.png`); the prompts' texts as one C unit (`title_texts.textrecords.inc.c`) with its texts as source text (`title_texts.strings.txt`); the end-command words between stored items and the unread rest of tables as `.bin` | [PRESENTATION.md](PRESENTATION.md) |
| the splash and intro overlay | `intro_overlay/` | its images (`*.ci8.png`, `*.ci4.png`) and palettes (`*.tlut.rgba16.png`); the end-command words between stored items, the padding and the unread rest of each 16-colour palette's table as binary pieces (`*.bin`) | [PRESENTATION.md](PRESENTATION.md) |
| the ending's data | `event_blob_a/` | its texts, NPC records, text pages and scenes as one C unit (`ending.textrecords.inc.c`) with its texts as source text (`ending.strings.txt`) | [PRESENTATION.md](PRESENTATION.md) |
| the staff credits | `event_blob_b/` | the camera paths (`paths.records.inc.c`), the image lists and the scenes (`lists.records.inc.c`), the credit images and their palettes | [PRESENTATION.md](PRESENTATION.md) |
| the epilogue | (`assets/` itself) | the 2D scene's tables (`epilogue_tables.records.inc.c`), the painting, its two palettes, the narration and its palette (`epilogue_*.png`) | [PRESENTATION.md](PRESENTATION.md) |
| main's interface data | (`assets/` itself) | the message window's, the menu sheet's, the background's and the gauges' images and palettes (`ui_*.png`); the save pages' texts and tables as one C unit (`save_menu.textrecords.inc.c`) with its texts as source text (`save_menu.strings.txt`) | [INTERFACE.md](INTERFACE.md) |
| the cutscene bank's interface part | (`assets/` itself) | the HUD's images and palettes (`hud_*.png`); the item records, names and descriptions as one C unit (`items.textrecords.inc.c`) with its texts as source text (`items.strings.txt`) | [INTERFACE.md](INTERFACE.md) |
| the item icons | `item_icons/` | the 32 icon slots and their two palettes | [INTERFACE.md](INTERFACE.md) |
| the Map page | `map_image_<n>/`, `map_card_jp_<n>/` | the six region maps and the four word cards: each a palette (`pal.tlut.rgba16.png`) and its CI8 image (`image.ci8.png`) | [INTERFACE.md](INTERFACE.md) |
| the Controller Pak manager's data | `pak_menu_module/` | `pak_menu_data.textrecords.inc.c`, which `src/pak_menu_module/pak_menu.c` includes as its .data: the five sprite lists, the frame count and the two frame buffers' addresses, the font metrics; the six messages as source text (`pak_menu_data.strings.txt`); its 37 images and 17 palettes as PNG-backed arrays (`*.ci4.png`, `*.tlut.rgba16.png`; below) | [SAVE.md](SAVE.md) |
| the effects' art in main's data | `effects/` | the flames' palettes and frames, the map dust's palette and frames, the second dust's texture, the spirit sparkle's frames: PNGs of the records files `src/game/sound.c` and `src/game/spirits.c` include in their .data (`flame_art`, `map_dust_art`, `dust2_art`, `sparkle_art`) | [EFFECTS.md](EFFECTS.md) |
| the opening speech | (`assets/` itself) | `opening_speech.textrecords.inc.c`, which `src/game/sound.c` includes in its .data, its text as source text (`opening_speech.strings.txt`) | [TEXT.md](TEXT.md) |
| the sound banks, their samples and the songs | `audio/` | `music_bank.audiobank.inc.c`, `sfx_bank.audiobank.inc.c`: the two bank files' records as typed C, each wavetable naming its sample; `music_samples.samplebank.s`, `sfx_samples.samplebank.s`: the two sample tables, each sample an `.incbin` of the build's encoding of its PCM file `samples/music/sample_NN.wav` or `samples/sfx/sample_NN.wav` (75 WAV files; `tools/vadpcm.py`); `songs.seqbank.s`: the sequence bank, each of the 44 songs an `.incbin` of `songs/song_NN.cmf` | [AUDIO.md](AUDIO.md) |

Every image and palette above is in the asset catalogue a build can write, with an identity that does not change,
its uses by the game's lists, code and tables, and the checks that hold its definition to those loads:
[CATALOGUE.md](CATALOGUE.md). The catalogue also holds the records a tool reads the families above through: the root
tables, every block with where the build put it, and the layouts of the records the tables lead to ([CATALOGUE.md](CATALOGUE.md),
"Records").

Every record is a symbol in `symbol_addrs.txt`, declared with its C type in its family's header (`include/boss_files.h`,
`monster_sets.h`, `maps.h`, `npcs.h`, `brian.h`, `spell_bank.h`, `interface_data.h`); the images' and raw pieces' names are in
`undefined_syms.jp.txt`. The names are structural: by file, set, map or model and index (`gMonSet0Mon10Anim0Part00Keys`,
`gMonSet0BaseData`). What stays binary pieces of the ROM is listed in [ARCHITECTURE.md](ARCHITECTURE.md), with what is not in C: content nothing
reads, the end-command words between stored items, the SDK's data and the RSP microcode, and four small pieces the game does load: the maps' three day
palettes (`sky_palettes`), a palette it turns each frame but draws nothing with (`rotating_palette`), the frame's viewport (`gSegment1Viewport`) and the
one colour of a message window's edge (`D_80061DE8`).
`tools/asset_patches.py` does not keep an edit to a binary piece.

The records are written by this repository's own splat segment types (`tools/splat_ext/`, which splat loads through
`extensions_path` in `eltail.jp.yaml`). They take each record's layout and field names from the project's C types,
which `tools/c_layout.py` reads from the headers. So the headers are the one definition of these formats, for the
build and for the tools alike. A member's array size is a number or a name that an integer `#define` in the headers
read gives (`SpellDef.effects[STATUS_SLOT_COUNT]`). splat's own types write the display lists, vertices and textures, and each texture is
declared in the format the game draws it in.

## How the records are written

A `textrecords` file (`tools/splat_ext/textrecords.py`) is a records file whose byte arrays are texts in the
dialogue's encoding: each text is in the `.strings.txt` file beside it, under its `@NAME`, and the C writes the array
as `NAME_TEXT`, which `tools/text_build.py` defines from that file at build time (`build/include/strings/<name>.h`).
A text may change length: the arrays after it move, and every pointer to one follows.

- Each record is a C array of its type, in ROM order. A record of a structure type is written one element a line,
  with the field names in a comment; words and bytes up to eight words or sixteen bytes a line. A name string is
  bytes: the monsters' and spells' names are in the HUD font's encoding ([TEXT.md](TEXT.md) gives them as the game
  spells them).
- A pointer is the name of the record it leads to, so it follows a change of layout: a record of the file, of the
  segment, or one the project gives a size in `symbol_addrs.txt` outside it (`NAME`, or `&NAME[k]` on one of its
  elements: the HUD's `gItemIconGreyGfx` loads `&gInventoryPalette[256]`). A `void*` field names a record of any type
  (`HudImage.image`, a CI4 or CI8 texture); any other pointer names a record of its own type. Between two records only
  the compiler's pad may lie: up to 3 zero bytes before a 4-byte record, up to 7 before an 8-byte one (`Gfx`, `Vtx`,
  `u64`). A display list's address the writer cannot name stops the extraction. A count that the game's code
  uses as an array's length is written `ARRAY_COUNT(that array)` where the two agree, so adding or removing an element
  keeps it right. Floats are the shortest decimals that give the same bits.
- A field named `unk...` is laid out by its type, but no code establishes what it means.
- **Raw data.** Bytes that nothing the game's C code is known to read as a type are declared `RawWord` or `RawByte`
  (`include/raw_data.h`): no type is claimed for them. A raw word that is the address of a named record is written as
  that name, so it still follows a layout change. Bytes that nothing reaches at all (end-of-list commands after a
  texture, alignment padding) are binary pieces.
- **Inferred lengths.** No field or constant states how long some tables are (a monster set's base records, its table
  of animation tables and its name table, a model's animation table and display-list table, and their like in the
  other families). Each is typed over the range the game's code is shown to index (the largest index used, plus one).
  That length is an inference, not a fact read from the data, and the comment over each such table starts "inferred
  length". What follows a table's inferred end is declared raw.
- **The boss files' records are all typed**: no record is raw, the two animations of one boss that the game's code
  does not play (Beigis' entries 7 and 8) are typed like the rest, and no table's length is marked as inferred.
- **The spell bank** is read whole to `gEffectsBlock` (0x800C0000) by `InitGraphics` and stays resident. It is packed
  on 8-byte boundaries, so its C units are runs of records between two images or raw pieces rather than one per list.
- **Data in its code's unit.** IDO starts and pads every unit's sections on 16 bytes. Where the original compiled
  data into one unit with its code, records on 4- and 8-byte boundaries can be no unit of their own, and a
  function's statics stay in its unit after them: the Controller Pak manager is the case. Its records file is
  written as any other, but `src/pak_menu_module/pak_menu.c` includes it before its functions (the yaml's
  `include_in`), so the records are that unit's .data in the original's order and `PakMenu_DrawText`'s font and
  spacing, its statics, follow them. The yaml gives the C file's own `.data` line, then the records unit at the
  same address; configure.py builds no object of the records file (its first line says it is included).
  The resident bank's HUD is the same case without code: every image from the HUD font's first palette on lies 8
  bytes past a 16-byte boundary, so the HUD's records (0x803A86F8) can start no unit; one records unit runs from the
  font, the last image on a 16-byte boundary, to the item records (`assets/hud_data.records.inc.c`).
  A records file can also stand in the middle of a C file's data, where the original's art lies among the file's own
  definitions on 4- and 8-byte boundaries (main's effects' art in `sound.c` and `spirits.c`): the C file includes it
  where that data stands, and the yaml gives, after the records unit, a `cdata` line at the address where the
  file's own definitions resume (`tools/splat_ext/cdata.py`: it ends the records unit's range, links nothing and
  writes nothing). A record only its own C file reads is declared in `include/included_data.h`, which only the
  records files include, so no other unit's IDO block numbers move (include/bss_order.h); a record other units
  read is declared once, in their header (`include/game/sound.h`, `include/game/spirits.h`), which the records
  writer also reads (`DECL_HEADERS`, `tools/splat_ext/anim.py`). A header that gains or loses declarations needs
  `python3 tools/bss_order.py fix`.
- **PNG-backed arrays.** An image or a palette among such records is written `TYPE NAME[] = NAME_PNG;   /* FILE */`
  (TYPE the element type its readers use: `u8` an image, `u16` a palette, `u32` the Controller Pak manager's glyph
  sheet; a wider TYPE also sets the array's alignment, and so where it lands when what comes before it changes size:
  `u64` an array the original keeps on 8 bytes, as zeldaret/oot declares textures, `u32` art the original keeps on
  4 (the flames'); `TYPE NAME[][N]` a set of frames the code indexes as rows of N, its picture the frames one under
  another):
  its bytes are the PNG beside the file, which `tools/png_arrays.py` converts at build time into
  `build/include/png/<name>.h` with the converter the build's other images go through. The picture is the source,
  kept as any image is (below). A picture of another size gives the array another size: the records after it move
  and every pointer to them follows; a record that states the picture's size (a sprite's width and height) is
  changed with it. The yaml's `images` list gives each array's kind (`ci4`, `ci8`, `i8`, `rgba16` or `tlut`), PNG,
  size and, for a
  colour-indexed one, the palette its PNG shows (a copy for viewing: colours change in the palette's own PNG).
  `tools/test_png_arrays.py` checks the build step, its wiring and its stops.

## Changing a file, and keeping the change

`./configure` rewrites `assets/` from the ROM every time it runs, so an edit made there does not last on its own.
`tools/asset_patches.py` keeps it apart, under `asset_patches/` at the same path, and the extraction puts it back:

- **text** (records, display lists, vertex runs) is kept as a unified diff against the generated text, which is
  kept beside the file as `FILE.pristine`;
- **an image** is kept whole (an edited PNG; its size may change, with the display list that loads it), with a
  `.base` file that names the image it replaces;
- **a sound** (a sample's WAV file under `audio/samples/`) is kept whole the same way; its length may change, with
  the codebook and loop of the wavetables that play it ([AUDIO.md](AUDIO.md), "A sample");
- **source text** (the dialogue bank, the NPC files' name pools) is kept the same way, and the build encodes it.

1. Run `./configure` once, so that `assets/` exists.
2. Edit a generated file. For example monster 0's `modelScale` in `assets/monsters_0/monster_data.records.inc.c`
   (`0.07f`; `0.105f` makes it half as large again, and changes much more than its picture: below), a keyframe in `assets/boss_guilty/records.anim.inc.c`, a
   texture, or a line of dialogue in `assets/dialogue_bank/npc.dialogue.txt`.
3. Keep the change: `python3 tools/asset_patches.py save FILE` (or `save --all` for every edited file).
4. Build: `ninja`. It writes the changed ROM to `build/eltail.jp.z64` and then compares it with the original's SHA-1,
   which now fails (`build/eltail.jp.z64: FAILED`): that comparison is for the original build, and a changed ROM is
   expected to fail it. If `ninja` stops with any other error, the ROM in `build/` is not the changed one.
5. Fix the cartridge header's boot checksum: `python3 tools/n64crc.py build/eltail.jp.z64`. The console's boot code
   checksums the megabyte after it (ROM 0x1000 to 0x101000, main's code and data) and does not start the game when
   the two words at 0x10 disagree. A change that moves later data changes the references to it in main, so most size
   changes reach that range; the tool rewrites the two words only when they differ, and `--check` only compares them.

At every later `./configure`, the generated files are written from the ROM again and the kept changes put back.

- **A text change applies exactly or not at all.** Made against this very generated text, each hunk must match at the
  line it names. Made against an earlier text (a newer version of the tools or the definitions changed the file), each
  hunk's context must occur exactly once after the previous hunk, and the extraction reports each hunk it placed so.
  Otherwise `./configure` stops and names the patch: make the change again and `save` it.
- **An image or a sound is put back** only when the freshly extracted one is the one its `.base` names; otherwise
  `./configure` stops and names it.
- **An edit not kept yet stops `./configure`** before the split would overwrite it: keep it with `save`, or drop it with
  `python3 tools/asset_patches.py restore FILE`.

`python3 tools/asset_patches.py check` applies every kept change in memory and reports; `list` lists them. A clean clone
of the repository, your ROM and your `asset_patches/` folder rebuild the same changed ROM. The repository ships no kept
changes: the original build uses none.

## What else a change affects

The records describe one game, so a number in one family is often read by the code of another: an enemy's size sets the distance from which it attacks, a room's camera
decides which trees are solid, a step in an animation is a step over the ground. Nothing in the build checks such agreements. Each page below says, field by field, what
follows from a change, what stays as it was, and what has to be changed with it. They were worked out from the code and counted from the data; where one was also tried in a
build, the page says so.

| To change | The records | What it affects |
|---|---|---|
| a monster or a boss, its moves, its animations; to add or move one | `monsters_<n>/`, `boss_<name>/`, `boss_data.records.inc.c` | [MONSTERS.md](MONSTERS.md#to-change-a-monster) |
| a spell, its look; to add one | `spell_bank/` | [SPELLS.md](SPELLS.md#to-change-a-spell); its colours: [EFFECTS.md](EFFECTS.md#changing-the-effects) |
| a room: its floors, walls, models, doors, chests, signs, spirits; to add one | `map_<nn>/`, and main's tables in `src/` | [MAPS.md](MAPS.md#changing-a-map) |
| the fights of a room | `map_<nn>/` | [MAPS.md](MAPS.md#what-each-field-of-a-rooms-fights-moves) |
| a room's cameras and light | `map_<nn>/` | [VIEW.md](VIEW.md#changing-the-view) |
| a person, what they say | the maps' NPC records, `npc_blob_<n>/`, `dialogue_bank/` | [NPCS.md](NPCS.md#changing-an-npc) |
| Brian: his animations, size and speed | `brian_anim_<nn>/`, `brian_model/`, `src/` | [PLAYER.md](PLAYER.md#changing-brian), [MOVEMENT.md](MOVEMENT.md#changing-movement-and-collision) |
| an item, the size of the inventory, a window, a menu page | `items.textrecords.inc.c`, `src/` | [INTERFACE.md](INTERFACE.md#changing-the-interface) |
| what a save holds | `include/game/save_format.h` | [SAVE.md](SAVE.md#to-save-more) |
| the intro, the ending, the epilogue, the staff credits | `event_blob_a/`, `event_blob_b/`, `epilogue_tables.records.inc.c`, the overlays | [PRESENTATION.md](PRESENTATION.md#changing-a-scene) |
| a sound or a song | `audio/` | [AUDIO.md](AUDIO.md#changing-the-audio) |
| the rules of a battle | `src/` | [BATTLE.md](BATTLE.md#changing-the-battle) |

## How the original stored its graphics

What the bytes show and what is inferred about how they were made are kept apart here, and the catalogue uses the same
words. The figures are from a census of the original ROM by the project's ROM walker, a research tool that is not part of this repository: it
follows the data from the code's own roots.

**The end-command words (what the bytes show).** An *end-command word* is 8 bytes equal to `gsSPEndDisplayList()`
(B8 00 00 00 00 00 00 00) stored between two items, outside any display list.
- Of the 4,516 8-aligned words with that value, 3,964 end display lists: 3,907 the walker had reached at the
  census (3,910 since its reader of the spell bank's lists no table names), 49 written in C, and 8 in bytes no
  reader walked then, whose commands decode back to an item boundary (segment 1's
  `gSegment1Raw_002F8`, a quad list no table names; three in the spell bank's bytes the readers left unpartitioned,
  raw records since, which the walker reads by their structure: a mesh of six quads no table names (a six-sided
  tube), its 24 vertices and the list that draws them, and an effect model no table names, its quad's list and a list
  of render modes ([EFFECTS.md](EFFECTS.md)); four short lists in the credits overlay's data). The other 552 are
  end-command words, and none of them has a valid command before it.
- Where they stand: after a stored item, its zero bytes to the next 8-byte boundary and, for a 16-colour palette kept
  in a 256-colour table, that table's zero tail; then the next stored item. None closes a block: the last item before
  collision, vertex or record data has none after it, but for one (below).
- By family: main's interface block 108 (after each sheet block, the palettes and the window art; INTERFACE.md); the
  title, intro and credits overlays and the staff credits' scenes (`event_blob_b`) 172 (after each image and each
  palette's table); the monster sets 170 and the NPC files 41 (between groups of textures); the outdoor maps 40 (after
  the textures the geometry lists use, a group with none inside it, then around each prop's texture, palette and raw
  item); the spell bank 17; two in map_29; one each in `interiors_common` and the held objects. None in the boss
  files, Brian's and Shannon's models, the skies, the item icons, the region blocks, `field_shared`,
  `gameplay_common`, the cutscene bank or the Controller Pak menu: there, and inside a group, an item starts where the
  one before ends (2,791 catalogued assets do).
- Exceptions to the pattern above, by name: the texture groups of map_29 and monsters_4 open with one, after their
  records; `interiors_common`'s one is after its first 27 textures, directly before a 0x800-byte raw item, and there
  is none around its 0x1000-byte raw item or the textures after it; the credits overlay's `gEpilogueSpritesEnd`
  stands between two records, the sprite records and the scene data.
- Readers: no list the readers walk, and no list in C, reaches one; no code in main or the overlays forms the address
  of one (`lui` with `addiu`, `ori`, a load or a store); a word elsewhere that equals one's link address names another
  block linked there (six of main's `gMapPageStrips` words, the Map page images'). The only loads that cover any are
  the views of ten menu-sheet kinds no code draws (23 words) and material 33's (`gSpellBankRaw_15BB0`; no effect
  model names material 33, a search of their materials): they read them as texels. So the words are *unreferenced*:
  no list, code site or pointer word the searches cover reaches one.
- Quest 64 (the USA ROM): of 560 runs of catalogued images both ROMs hold, 557 are followed the same way, a word or
  not, at their counterpart (the occurrence whose preceding bytes match longest). Of the other three, one is an 8-byte
  run whose counterpart cannot be told apart, and two follow the games' own differences: the intro's cursor palette,
  after which Eltale's overlay has its read-only data where Quest 64 has a word and more stored items, and the
  epilogue's painting, which Eltale follows with a word and its own narration image and Quest 64 with its next
  palette. The words are Quest 64's convention as much as Eltale's.

**How they were made (inferred).** The likeliest reading is that the developer's asset converter wrote each group of
stored items as display-list data (an array of 64-bit words) and ended the group with `gsSPEndDisplayList()`, as a
source file of display-list data ends; the game never executes such a group. What supports it: the value is exactly
that command; every word is 8-aligned, with zero bytes before it to the boundary, as an array of 64-bit words is laid
out; it follows images, palettes, a palette's full 256-colour table and other data alike (the staff credits' camera
paths), so it marks the end of a stored group, not a kind of data; and Quest 64's data has it in the same places. What
does not settle it: no source file or tool of the developer is known, and nothing the game reads explains why some
groups end with one and others not (a map's geometry textures form one group; the boss files have none).

**Stored items nothing reads.**
- Of the 26 CI8 map textures, 24 follow a 256-colour RGBA16 palette no list loads, 0x200 bytes (map_00's three are
  before `gMap00Tex_02`, `_03` and `_04`): by its place and content, the palette the texture was converted with.
  `gMap01Tex_09` follows 0x1F0 bytes like them, after `gMap01Tex_08`, whose loads read all its 0x400 bytes; map_29's
  lava texture follows none (its lists load `gLavaPalette`). The maps' lists load `gMapPalette` instead, the palette
  FadeMapPalette fades between the day palettes (sky_palettes, 0xD86170), so a stored palette changes nothing on
  screen. On the colours its texture uses, it is day palette 0, or within one step, in maps 8, 9 and 11, and differs
  elsewhere (in map 12 on 14 of 30 colours; `gMap05Tex_51`'s by up to 24 five-bit steps). They are *unreferenced*: no
  list, palette load or code constant names them, and each of the 12 words elsewhere that equal one's address (ten
  in other maps' lists, one in `interiors_common`'s, `gMapTable[31]`'s in main) names another block linked there.
- Three 32 x 32 RGBA16 images no list loads, by their content: a tree canopy in map_01 (+0x2DE90) and in map_06
  (+0x21B60), each after the first prop's palette, and a brick wall in map_03 (+0x20AC0), before `gMap03Tex_32`'s
  palette. Quest 64's maps hold them at the same offsets, and no texture load of either game names them. They stay
  binary pieces: nothing loads them, so nothing proves their format.
- The ten menu-sheet kinds with 8 stored bytes (2, 3, 8, 9, 31, 52, 53, 62, 64, 65): `DrawMenuSprite` draws only the
  kinds its callers name and the sliders' three, the numbers only kinds 10 to 19 and 72 to 81, and
  `gMenuDigitTextures` is read nowhere else, so these kinds are *demonstrably unused*: every reader is enumerated and
  none reaches them.

**For a modification.** No list, code site or pointer word the searches cover reaches an end-command word, so a new or
moved item needs none. Only the views of the menu kinds no code draws, and material 33's, read some as texels; the
catalogue keeps a hash of those bytes ([CATALOGUE.md](CATALOGUE.md)).

## Kept changes hold lines of the original game's data

A kept change is a diff of generated text, an image or a sound, and all of them are written from your ROM. A patch's
context lines, and the lines it replaces, are the original game's records; a kept image is the whole picture. Sharing
them shares that data. A kept sound is the WAV you saved: the game's sample if you edited it, or your own recording if
you replaced it.

## Limits

- **Room.** A changed file must still fit the RAM it is loaded into, and the linker refuses a build where it does not:
  a boss file must end at or before the depth buffer (`gDepthBuffer`), a monster set at or below `gShannonActorData`
  (0x802A0000), a map before the ending's data (`gEventBlob`), a Map page file at or above `gEventBlob` and ending at or below
  field_shared's RAM (`D_801E0000`), the spell bank at or below 0x80100000, and main's own
  RAM before the spell bank. The maps' shared blocks (`gameplay_common`, `interiors_common`, `field_shared`, the six
  region blocks) are built from typed sources: a region block must end below 0x80200000 and field_shared below the
  region block; gameplay_common and interiors_common move the maps linked at their end, each of which must still end
  before `gEventBlob` ([MAPS.md](MAPS.md)). A sky's textures must fit LoadMap's fixed 0x4000-byte read and its four
  palettes the 0x800-byte one; the lists in segment 1 that draw the skies load the texture buffer at fixed offsets and
  are shared (skies 0-1, skies 3-7), so a sky's last texture can change size with its list's load, an earlier one
  only with every load after it, and a shape change in a shared list changes every sky that uses it. The link asserts that a sky is no longer than
  the two reads (0x4800 bytes); LoadMap reads the full 0x4000 even after a shorter sky, so it loads the next file's
  first bytes as well (the next sky's, or after sky 7 the Controller Pak manager's), which no list draws. Each family's
  page gives its own bounds.
- **ROM size.** A grown file moves everything after it, and the ROM grows past 16 MiB (by the net change; the fill at
  the end is not trimmed). Emulators (ares, Project64) run it; real hardware and flash cartridges have not been tried.
- **What was tested.** For the monster sets, in one field area: a fight against a monster stored after a size change,
  with its animations and AI options exercised, and changes to one monster's animation keys and another's
  `modelScale`. For the boss files: one boss (Guilty), with a size change inside his file and an added animation key,
  through his speech and fight. The other families' pages list theirs. In an emulator and on Project64; every other
  path is untested in a changed build.
- **The HUD's names** are bytes in the generated records, not source text: change one with the bytes the HUD font's
  codec gives ([TEXT.md](TEXT.md)).
