# Adding across the systems: a new NPC who gives a new item

[Documentation](README.md) · Data and tools

This page follows one addition that crosses the game's systems: an NPC placed in an existing room, with a model the room
already loads, who says new lines and gives a new item of an existing type, with the item's own record, name,
description and icon. It states what links each system to the next, the limit each one sets, and a recipe that builds
the changed ROM from a clean clone. The original build stays byte-identical: everything below is a modified build
([ASSETS.md](ASSETS.md), "Changing a file, and keeping the change").

The example was built from this source: a townswoman, Hanna (ハンナ), in the room where a new game begins (map 13, Melrode
Monastery, submap 17, the Grand Abbot's), who gives herb tea (ハーブティー), a new item 26 that restores 30 HP and 5 MP in the
field or in battle.

The addition needs no code of its own, and its picture goes into a slot that the game has. For a new C file, or pictures
beyond the game's own slots, see [NEW_FILES.md](NEW_FILES.md).

To choose a place: [WORLD_INDEX.md](WORLD_INDEX.md) lists what every room already holds, and
`python3 tools/world.py plan 13.17` draws the room with all of it. To see whether a change to a door, a boss or a key
item's giver cuts the story off or changes its order, run `python3 tools/world.py json` on the changed build and compare
its `progress` with the original's. It is a model of what the doors, the bosses and the walls connect. It shows where a
change breaks the way, but not that the changed game can be finished ([WORLD.md](WORLD.md#the-data-for-tools) lists what
it leaves out). To choose a spell for an item or an enemy, or an enemy to drop the item: [SPELLS.md](SPELLS.md) and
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

## What links them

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
- **The gift.** The talk type `NPC_TALK_ITEM`: `StartNPCTalk` counts the item (`CountItem`). With none, it shows
  `message` and adds the item (`AddItemToInventory`), and the item sound plays when the talk ends; with one, it shows
  `altMessage` and gives nothing. No message names the item: the NPC's own lines must. It gives again whenever Brian
  holds none, so a gift he uses up can be had again, as the monastery's mint leaves (map 13, submap 7). It checks no
  room: at a full inventory (150 items, which the original's data never reaches: [INTERFACE.md](INTERFACE.md)) its item
  would go to the 151st byte, which no count or list of the 150 slots sees (only the item bar's right arrow, which would
  then point at nothing), and the NPC would give it again. Content that adds items to collect can reach that.
- **The model** must be in the file the submap's area loads (`Submap.area`, `LoadNPCArea`; [NPCS.md](NPCS.md)) or be
  Shannon's: a record names a model by its address, and only the area's file is in RAM. The example takes map 0's NPC
  2's model (`gNpcArea0Chr0D288Anims`, area 0, as the monastery's), with its talk animation 3.
- **A name from another file** is accepted only where the build is told it is meant. `./configure` checks that every
  name a generated file uses is its own or one `symbol_addrs.txt` scopes to its segment as well
  (`tools/check_asset_names.py`): splat names addresses from the symbols it knows, and a name of another file's record
  at a coincident address would not follow that record in a modified build. The original's map records name only the
  models their own map's records use, each scoped to that map with a line
  `NAME = ADDRESS; // segment:map_NN defined:True`. A map that names another map's model gets the same line for itself:
  the example's model was scoped to map 0 only, and `./configure` stopped on map 13's new record until a
  `segment:map_13` line was added.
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
- **Main keeps its addresses, not its bytes.** No function or variable of main moves, once the .bss order is kept (the
  recipe's step 5): the header edits change IDO's order of a unit's .bss (`src/interface/start_menu.c`'s, here), and
  `tools/bss_order.py fix` restores the original's ([DECLARATIONS.md](DECLARATIONS.md)). But 223 of main's words change,
  all of them addresses that the link writes:
  - the ROM offsets in six tables (`gNpcBlobs`, `gMapTable`, `gMonsterSets`, `gSkyRecords`, `gBrianAnimRom`,
    `gMapPageImages`);
  - address constants in the code of 25 functions. Some are the ROM offsets that the loaders build (`mainproc`,
    `InitGraphics`, `LoadNPCArea`, `StartNPCText`, `LoadSignText`, the overlay loaders and others). The rest are the
    addresses in the resident bank that the grown item tail moved: the item names' and descriptions' tables in
    `BuildPickupMessage` and `ItemMenu`, `gInventoryPalette`, the item lights in `UseHealingItem` and `UseWings`, the
    boss tables in `DrawBoss`, `SpawnBoss`, `StartBossScene` and `OnBossDefeated`.
- **The ROM grows** by the net change: the end fill moves and is not trimmed, so the example's ROM is a few hundred
  bytes over 16 MiB.

## The recipe

1. Set the repository up as for the original build: clone it, put your ROM into it as `baserom.jp.z64`, and run
   `tools/setup.sh`, then `./configure`.
2. The tracked files: in `src/interface/item_ids.h`, the new item's id, `#define ITEM_HERB_TEA 26`, on a line of its own
   under the last item's; in `src/interface/interface_data.h`, `ITEM_COUNT` 27 and `ITEM_RECORD_COUNT` 27, and
   declarations of `gItemName26` and `gItemDescription26`; in `src/actors/npc_data.h`, the new name's; in
   `symbol_addrs.txt`, the model scoped to map 13
   (`gNpcArea0Chr0D288Anims = 0x8021B978; // segment:map_13 defined:True`, beside its map 0 line).
3. The generated files:
   - `assets/interface/items/items.textrecords.inc.c`: after the last record item 25's, all zeros, and item 26's,
     `{ ITEM_USE_FIELD | ITEM_USE_BATTLE, ITEM_TYPE_HEAL, 30, 5, 0, 0 }`; the arrays `gItemName26` and
     `gItemDescription26` after 25's; `gItemName26` and `gItemDescription26` at the end of the two pointer tables;
   - `assets/interface/items/items.strings.txt`: `@gItemName26` and `@gItemDescription26` with their texts;
   - `assets/text/npc.dialogue.txt`: the two strings at the end;
   - `assets/actors/people/shared/area_0/names.npcnames.txt`: the name at the end;
   - `assets/world/maps/13_melrode_monastery/records_456C0.maprecords.inc.c`: the record at the end of `gMap13Npcs`. Its
     first fields are `17, NPC_TALK_ITEM, 1, 0, ITEM_HERB_TEA`: the submap, what a talk does, that she stands still, no
     flags, and the gift;
   - `assets/interface/items/icons/26.ci8.png`: the icon (16 x 16, the shared palette's indices).
4. Keep the changes, `python3 tools/asset_patches.py save --all`, and run `./configure` again (the split, the kept
   changes put back, the names checked).
5. Build: `ninja`. The ROM step's SHA-1 check fails, as for any modified build. The header edits also reorder a unit's
   .bss as IDO lays it out (here `src/interface/start_menu.c`'s): the same step prints a `FAIL` line naming it, and
   main's variables would move. Run `python3 tools/bss_order.py fix`, which sets the pads that keep every unit's .bss at
   the original's offsets ([DECLARATIONS.md](DECLARATIONS.md)): here the unit's own `BSS_ORDER_PAD` slot, 69 to 67 in
   `src/interface/start_menu.c`. Then `ninja` again: now the SHA-1 check alone fails. Then
   `python3 tools/n64crc.py build/eltail.jp.z64`.
6. To hand the change on: the `asset_patches/` folder and the tracked files' diff (the three headers,
   `src/interface/start_menu.c`'s pad and `symbol_addrs.txt`). A clean clone given both, configured and built, makes the
   same ROM, with no step run by hand.

## How this was checked

The example was built from three clean clones by a recorded script, each build one `ninja` run with no step run behind
it:
- the original: its SHA-1 is the original's;
- the change, made as the recipe says. Its first build named `src/interface/start_menu.c`'s .bss, and after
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
