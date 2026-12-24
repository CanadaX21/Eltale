# Adding content: a new NPC who gives a new item

[Documentation](README.md) · Data and tools

This guide adds an NPC to an existing room. The NPC uses a model that the room already loads, has new dialogue, and
gives Brian a new item of an existing type, with its own record, name, description and icon. The guide explains how the
systems involved refer to each other, what limits each of them imposes, and how to build the changed ROM from a clean
clone. The result is a modified build ([ASSETS.md](ASSETS.md#changing-a-file-and-keeping-the-change)).

The example was built from this source: a townswoman, Hanna (ハンナ), in the room where a new game begins (map 13, Melrode
Monastery, submap 17, the Grand Abbot's), who gives herb tea (ハーブティー), a new item 26 that restores 30 HP and 5 MP in the
field or in battle.

The addition requires no new code, and its icon uses a slot that is empty in the original. To add C files, or images
beyond the existing slots, see [NEW_FILES.md](NEW_FILES.md).

To choose a location, use [WORLD_INDEX.md](WORLD_INDEX.md), which lists the contents of every room, and
`python3 tools/world.py plan 13.17`, which draws a plan of one. If you change a door, a boss or the source of a key
item, run `python3 tools/world.py json` on the changed build and compare its `progress` with the original's. The tool
models the connections made by doors, bosses and walls, so it can show that a change blocks the story or alters its
order. It cannot prove that the changed game can be completed ([WORLD.md](WORLD.md#the-data-for-tools) lists what the
model omits). To choose a spell for an item or an enemy, or an enemy to drop the item, see [SPELLS.md](SPELLS.md) and
[MONSTERS.md](MONSTERS.md).

## The systems an addition crosses

| System | What the example adds | Where it is written | What links it | Its limits |
|---|---|---|---|---|
| Item id | `ITEM_HERB_TEA`, 26 | `src/interface/item_ids.h` | the name stands for the number wherever a record or the code means the item | one byte; 0xFF (`ITEM_NONE`) is no item |
| Item records | item 26's record; item 25's first | `assets/interface/items/items.textrecords.inc.c` (`gItemData`) | the item id: `gItemData[id]` | `ITEM_RECORD_COUNT` rows (`src/interface/interface_data.h`); the use bits and type the item code reads ([INTERFACE.md](INTERFACE.md)) |
| Item texts | a name and a description | `assets/interface/items/items.strings.txt`; the two arrays and the two table rows in the records file | `gItemNamePtrs[id]`, `gItemDescriptionPtrs[id]` | `ITEM_COUNT` rows each; a description line holds 16 glyphs (the original's longest) |
| Item icon | slot 26 | `assets/interface/items/icons/26.ci8.png` | `ItemMenu` reads slot id from the ROM | 32 slots (an id past them reads the text palettes); the icons' shared palette |
| Dialogue | two strings | `assets/text/npc.dialogue.txt`, at its end | `NpcRecord.message`, `.altMessage`: u16 offsets, written as the strings' names | `MESSAGE_TEXT_SIZE` bytes a string; the NPC part below 64 KiB |
| NPC name | one name | `assets/actors/people/shared/area_0/names.npcnames.txt`, at its end; declared in `src/actors/npc_data.h` | `NpcRecord.name`, an address in the area's file | `SPEAKER_NAME_SIZE` (0x20) bytes |
| NPC | one record | `assets/world/maps/13_melrode_monastery/records_456C0.maprecords.inc.c` (`gMap13Npcs`); the model's scope to map 13 in `symbol_addrs.txt` | the map header's NPC list (its count is the list's `ARRAY_COUNT`) | `NPC_MAX` (16) records one submap; a model of the submap's area file |
| Inventory | nothing | | the item id, one byte | `INVENTORY_SIZE` (150) slots; 0xFF is an empty slot, so ids stop at 0xFE |
| Save | nothing | | the inventory, saved whole ([SAVE.md](SAVE.md)) | the format is unchanged |

<a id="what-links-them"></a>

## How the systems refer to each other

- **The item id** is one byte everywhere: the inventory's slots, an NPC's gift (`talkParam`'s low byte), a map object's
  `item`, a monster's `itemDrop`. The same id indexes the records, the names, the descriptions and the icon block.
  `ITEM_COUNT` and `ITEM_RECORD_COUNT` (`src/interface/interface_data.h`) count the ids and the records, and the
  generated tables check their rows against them as they build: a table of another length stops the build.
- **Item 25 first.** The original's records stop at item 24: item 25 (闇の牢獄のカギ, `gMap34Npcs[0]`'s gift) has a name, a
  description and an icon, but `gItemData[25]` reads the first name's bytes ([INTERFACE.md](INTERFACE.md), "Memory
  hazards"). A new id 26 needs a record for 25 before it. An all-zero record keeps item 25 as it plays: it has no use
  bit, so `CheckIfItemUsable` refuses the item before it reads the type, as the original's bytes there (0xA0C0, no use
  bit) do. No other code reads a record: `UseItem` and Brian's use state run only for an item that passed that check,
  and `RemoveKeyItem` has no caller. The records are not saved (the inventory holds ids), so the record changes no save.
- **The gift.** An NPC with the talk type `NPC_TALK_ITEM` gives an item. `StartNPCTalk` counts how many of it Brian
  holds (`CountItem`).
  - If he holds none, the NPC shows `message` and the item is added (`AddItemToInventory`). The item sound plays when
    the conversation ends.
  - If he holds at least one, the NPC shows `altMessage` and gives nothing.

  The game shows no message of its own that names the item, so the NPC's text must do so. Brian can receive the item
  again whenever he holds none, as with the monastery's mint leaves (map 13, submap 7).

  The code does not check for free space. With a full inventory of 150 items, the item would be written to the 151st
  byte. The functions that count or list the 150 slots do not see it, so the NPC would give it again. Only the item
  bar's right arrow reacts, and would then point at nothing. The original's data never fills the inventory
  ([INTERFACE.md](INTERFACE.md)), but content that adds collectable items can.
- **The model** must be in the file the submap's area loads (`Submap.area`, `LoadNPCArea`; [NPCS.md](NPCS.md)) or be
  Shannon's: a record names a model by its address, and only the area's file is in RAM. The example takes map 0's NPC
  2's model (`gNpcArea0Chr0D288Anims`, area 0, as the monastery's), with its talk animation 3.
- **Using a model from another file.** A map's records may use a symbol from another file only if `symbol_addrs.txt`
  allows it for that map. Add a line of the form `NAME = ADDRESS; // segment:map_NN defined:True`. The example's model
  was listed only for map 0, so `./configure` stopped at map 13's new record until a `segment:map_13` line was added.

  The check (`tools/check_asset_names.py`) exists because several files are loaded at the same RAM addresses. splat
  finds names by address, so it can pick the name of an unrelated record in another file. The original ROM would still
  match, but in a modified build the reference would follow the wrong record. In the original, a map's records refer
  only to the models that the map itself uses, and each of those has such a line.
- **The list's order.** `SpawnNPCs` gives the submap's records the next `gNpcs` slots in list order. When a new game
  starts, `SetupNPCs` opens the opening speech with `gNpcs[0]`'s name, the Abbot's: in that room a new record goes after
  his. `SpawnNPCs` counts nothing, so `NPC_MAX` is the most records one submap may name.
- **Strings.** A new string goes at the end of the NPC part under a name that is a C identifier
  (`DLG_NPC_HERB_TEA_GIVE`); the build gives it its offset ([TEXT.md](TEXT.md)). The records hold u16 offsets, so the
  part stays below 64 KiB (the build stops past it), and a string is at most `MESSAGE_TEXT_SIZE` bytes. The sign part
  after it moves, and `LoadSignText`'s base (`gDialogueSignsRom`) with it. `StartNPCText` always reads 0x4B0 bytes, so
  the last strings' reads run on into the sign part; the message stops at its end mark.
- **Names.** A new name goes at the end of its area's pool and is declared in `src/actors/npc_data.h`. Its 0x20-byte
  copy (`SPEAKER_NAME_SIZE`) reads past the file's end, as the pools' last names always have; the window shows a name to
  its 0xFF.
- **Texts.** Every text here is in the dialogue font's encoding, and only the glyph table's characters encode: the build
  stops on any other (庭 and 茶, for example, are not in the font).
- **The icon.** Slots 26 to 31 of the icon block are empty in the original. The icons share two palettes, colour for the
  cursor's item and grey for the others, so a new icon is drawn in the shared palette's indices and its grey form comes
  from the grey palette.
- **The save.** Its format does not change: the inventory saves ids. A save that holds item 26 belongs to the modified
  build: the original game would read item 26 past its tables.
- **Main keeps its addresses, not its bytes.** No function or variable of main moves once the order of its uninitialised
  variables (`.bss`) is restored (steps 5 and 6 below): the header edits change that order in one file,
  `src/interface/start_menu.c`, and `tools/bss_order.py fix` restores it ([DECLARATIONS.md](DECLARATIONS.md)). But 223
  of main's words change, all of them addresses that the link writes:
  - the ROM offsets in six tables (`gNpcBlobs`, `gMapTable`, `gMonsterSets`, `gSkyRecords`, `gBrianAnimRom`,
    `gMapPageImages`);
  - address constants in the code of 25 functions. Some are the ROM offsets that the loaders build (`mainproc`,
    `InitGraphics`, `LoadNPCArea`, `StartNPCText`, `LoadSignText`, the overlay loaders and others). The rest are the
    addresses in the resident bank that the grown item tail moved: the item names' and descriptions' tables in
    `BuildPickupMessage` and `ItemMenu`, `gInventoryPalette`, the item lights in `UseHealingItem` and `UseWings`, the
    boss tables in `DrawBoss`, `SpawnBoss`, `StartBossScene` and `OnBossDefeated`.
- **The ROM grows** by the net change: the end fill moves and is not trimmed, so the example's ROM is a few hundred
  bytes over 16 MiB.

<a id="the-recipe"></a>

## Building the example

In the diffs below, only the lines marked `+` and `-` change. The other lines show where the change belongs.

1. Set the repository up as for the original build: clone it, copy your ROM into it as `baserom.jp.z64`, and run
   `tools/setup.sh`, then `./configure`.
2. Edit the four files that git tracks.

   `src/interface/item_ids.h`, the new item's id:

   ```diff
    #define ITEM_DARK_GAOL_KEY  25   /* 闇の牢獄のカギ */
   +#define ITEM_HERB_TEA       26
   ```

   `src/interface/interface_data.h`, the two counts and the declarations of the new texts. `ITEM_RECORD_COUNT` rises by
   two because item 25 also receives a record:

   ```diff
   -#define ITEM_COUNT 26
   -#define ITEM_RECORD_COUNT 25
   +#define ITEM_COUNT 27
   +#define ITEM_RECORD_COUNT 27
   ```

   ```diff
    extern u8 gItemName25[];   /* item 25's name, gItemNamePtrs[25], Dark Gaol Key */
   +extern u8 gItemName26[];
   ```

   ```diff
    extern u8 gItemDescription25[];   /* item 25's description, gItemDescriptionPtrs[25] */
   +extern u8 gItemDescription26[];
   ```

   `src/actors/npc_data.h`, the declaration of the new NPC's name:

   ```diff
    extern u8 gNpcArea0Name_5FC3C[];
   +extern u8 gNpcArea0Name_Hanna[];
   ```

   `symbol_addrs.txt`, the permission for map 13 to use the model:

   ```diff
    gNpcArea0Chr0D288Anims = 0x8021B978; // segment:map_00 defined:True
   +gNpcArea0Chr0D288Anims = 0x8021B978; // segment:map_13 defined:True
   ```

3. Edit the generated files.

   `assets/interface/items/items.textrecords.inc.c`: the two item records, the two text arrays, and their rows in the
   pointer tables:

   ```diff
        /* ITEM_ELETALE_BOOK   */ { ITEM_USE_FIELD | 0x4, ITEM_TYPE_NONE, 0, 0, 0, 0 },
   +    /* ITEM_DARK_GAOL_KEY  */ { 0, ITEM_TYPE_NONE, 0, 0, 0, 0 },
   +    /* ITEM_HERB_TEA       */ { ITEM_USE_FIELD | ITEM_USE_BATTLE, ITEM_TYPE_HEAL, 30, 5, 0, 0 },
   ```

   ```diff
    u8 gItemName25[] = gItemName25_TEXT;
   +u8 gItemName26[] = gItemName26_TEXT;
   ```

   ```diff
    u8 gItemDescription25[] = gItemDescription25_TEXT;
   +u8 gItemDescription26[] = gItemDescription26_TEXT;
   ```

   ```diff
        /* ITEM_DARK_GAOL_KEY  */ gItemName25,
   +    /* ITEM_HERB_TEA       */ gItemName26,
   ```

   ```diff
        /* ITEM_DARK_GAOL_KEY  */ gItemDescription25,
   +    /* ITEM_HERB_TEA       */ gItemDescription26,
   ```

   `assets/world/maps/13_melrode_monastery/records_456C0.maprecords.inc.c`: the NPC, as the last record of `gMap13Npcs`.
   She is in submap 17, stands still (kind 1) and gives item 26. The comment above the array names the fields:

   ```diff
        { 6, NPC_TALK_MESSAGE, 1, 0, 0, DLG_NPC_1F88, 0, 0, gNpcArea0Chr20F14Anims, gNpcArea0Name_5FC30, 0, { 0, 0 }, 4.0f, 0.0f, 1.5708f, 0.07f },
   +    { 17, NPC_TALK_ITEM, 1, 0, ITEM_HERB_TEA, DLG_NPC_HERB_TEA_GIVE, DLG_NPC_HERB_TEA_HELD, 0, gNpcArea0Chr0D288Anims, gNpcArea0Name_Hanna, 3, { 0, 0 }, -18.0f, -18.0f, -0.4182f, 0.07f },
   ```

   Append the texts to the end of three files, each under its `@NAME` line ([TEXT.md](TEXT.md#the-dialogue-font) lists
   the codes). The spaces that begin a continued line of dialogue are full-width (U+3000).

   `assets/interface/items/items.strings.txt`:

   ```text
   @gItemName26
   {pal 0}{font 0}ハーブティー

   @gItemDescription26
   {pal 0}{font 0}修道院のハーブをせんじたもの。\n
   HP30、MP5回復
   ```

   `assets/text/npc.dialogue.txt`, what she says when she gives the tea, and when Brian still has some:

   ```text
   @DLG_NPC_HERB_TEA_GIVE
   {pal 0}{font 0}「あら、精霊僧さん。旅に出るんですってね。\n
   　これ、修道院のハーブでいれたハーブティーよ。\n
   　体力と魔力を、少しだけ回復してくれるわ。\f
   　よかったら、持っていってちょうだい。\n
   　気をつけて行ってらっしゃいね」

   @DLG_NPC_HERB_TEA_HELD
   {pal 0}{font 0}「ハーブティーは、まだ残っているわね。\n
   　なくなったら、また来てちょうだい」
   ```

   `assets/actors/people/shared/area_0/names.npcnames.txt`:

   ```text
   @gNpcArea0Name_Hanna
   {pal 0}{font 0}ハンナ
   ```

   `assets/interface/items/icons/26.ci8.png`: draw an icon of 16 x 16 pixels with the colours of the file's own palette,
   which all icons share.
4. Save the changes to the generated files with `python3 tools/asset_patches.py save --all`, then run `./configure`
   again. It extracts the files, applies your changes and checks the names.
5. Run `ninja`. Two messages are expected. The comparison with the original reports `FAILED`, as for any modified build.
   A `FAIL` line also names `src/interface/start_menu.c`, because the new declarations in the headers changed the order
   in which IDO places that file's uninitialised variables.
6. Run `python3 tools/bss_order.py fix`. It restores the original order by adjusting the file's `BSS_ORDER_PAD` value,
   here from 69 to 67.
7. Run `ninja` again. Now only the comparison with the original fails.
8. Run `python3 tools/n64crc.py build/eltail.jp.z64` to update the boot checksum.

To share the change, provide the `asset_patches/` folder and a diff of the tracked files (the three headers,
`symbol_addrs.txt`, and the new pad value in `src/interface/start_menu.c`). Applying both to a clean clone and then
running `./configure`, `ninja` and `tools/n64crc.py` produces the same ROM.

## How this was checked

The example was built in three clean clones by a script of the project, which is not part of the repository. Each build
was a single `ninja` run:
- the original: its SHA-1 is the original's;
- the change, made by following the steps above. Its first build named `src/interface/start_menu.c`'s .bss, and after
  `tools/bss_order.py fix` the build's only failed step was the original's SHA-1 check;
- a clean clone given only the handed-on files, configured and built with no step run by hand, whose ROM equals the
  change's.

In the changed build every symbol follows its section, every byte that differs from the original's is explained by a
relocation or is the addition's own, and main's functions and variables keep their addresses. The addition reads back
from the ROM as asked:
- 27 records (0-24 as the original's, 25 all zeros, 26 the herb tea's), and 27 names and descriptions, each pointing at
  its array, the original texts unchanged;
- icon 26 drawn, and slots 27-31 empty;
- the original strings at their offsets, the two new ones after them, and the sign part moved with its base;
- the new name in area 0's pool, map 13's ninth record naming its model, name and strings, and every submap within
  `NPC_MAX`.

**Played** in Project64, from a new game: the opening speech still the Abbot's; Hanna was in the room. She spoke her
first line and gave the tea while Brian held none, and her other line while he held one. The item's icon, name and
description showed in the item bar. The tea healed 30 HP and 5 MP (and only what was missing when HP and MP were nearly
full), left the bar as the use began, and was given again on the next talk. A save at an inn kept it, and the load after
a reset restored it.
