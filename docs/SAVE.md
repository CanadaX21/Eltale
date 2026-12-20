# Saves and the Controller Pak

[Documentation](README.md) · Storage and memory

The game keeps its saves on the Controller Pak, one pak note per save, up to 16. This page describes what a save holds,
where that state lives in RAM, how the game writes, finds, loads and deletes saves, the Controller Pak manager that runs
at power-on, the tools that read the format from this source, and what a modified build or a port must keep.

**Where to find the rest.** The format's constants are in `src/interface/save_format.h`, and `tools/save_format.json` is
the definition for programs. [INTERFACE.md](INTERFACE.md) has the save pages as the player sees them.

**On this page:** [What a save holds](#what-a-save-holds) · [How the game uses it](#how-the-game-uses-it) · [The
boot-time Controller Pak manager](#the-boot-time-controller-pak-manager) · [Tools](#tools) · [Original and modified
builds](#original-and-modified-builds) · [For a port](#for-a-port) · [Limits](#limits)

## What a save holds

A save is a pak note of `SAVE_NOTE_BYTES` (0x200 bytes, two of the pak's 256-byte pages). It has the company code `"9C"`
(0x3943), the game code `"NETJ"` (0x4E45544A) and the note name `gSaveNoteName` (エルテイル in the pak's character set: 53 78
62 51 78, then zeros). Its extension letter is its own: `SaveToPak` gives a new save the lowest letter from 0x10, the
pak's `0`, that no listed save uses. Inside the note:

| Offset | Bytes | Part | Written from | Read into |
|---|---|---|---|---|
| 0x000 | 0x80 | the save list's record | a `gSaveList` entry (`SaveSlot`, 0x68), filled by `WriteSaveRecord` | `gSaveRecordBuffer` + `gSaveRecordBufferTail` (`ScanSaveList`) |
| 0x080 | 0xE0 | the save data | `gSaveData` (`SaveData`, 0xC8) | `gPakReadBuffer` (`LoadSaveSlot`) |
| 0x160 | 0xA0 | nothing | never written: it keeps what the pages held | never read |

- `SaveSlot`: Brian's stats (`BrianData1`, 0x38), the play time (each room's partial minute lost: [VIEW.md](VIEW.md))
  and day count, the map and room, the Return and Exit spells' destinations, the respawn map, room and entrance, the
  message speed and music volume, the cleared flag.
- `SaveData`: the opened map objects (0x20 bytes), the spirits found (0x10), the inventory (0x97), the first story-flag
  byte.
- Each part is written in its full size from a smaller variable, so each carries the 0x18 bytes of RAM after it: a
  record carries the next `gSaveList` entry's first bytes (after the sixteenth, `gSaveData`'s), the data carries
  `gSaveRecordBuffer`'s (the last record the list's scan read). The loads never read those bytes back; seen in ares as
  another save's stats inside a record. The read buffers are declared in the parts' full sizes (the record buffer as
  `gSaveRecordBuffer` and `gSaveRecordBufferTail`), and the link asserts both places (the tail right after the record
  buffer, `gPakReadBuffer` past their 0x80 bytes), so no read runs into other state.
- No checksum of the game's own: the pak's file system checks its directory and inodes, not a note's bytes.
- Not saved: the time of day; Brian's position (a load puts him at `gRespawnLocationTbl`'s place for the saved map and
  room, 17 rows, else at the room's entrance 0); `gStoryFlags[1-3]`; `gGameState`'s bits but the cleared flag. The 17
  rows match the 17 inns' rooms (saving is only at an inn) but one: the inn in map 23 room 19 has no row, and the table
  has one for map 23 room 20, where no inn is. So a save made at that inn loads with Brian at its room's entrance 0 (x
  0.0, z 19.5), just inside the door, and a defeat after a rest there takes him there too; the row for room 20 is never
  used. (Read from the data and the code.)
- Saved but not kept: Brian's radius (`stats.radius`). Every load ends in `RespawnAtSavePoint`, which sets it to 50.0,
  so an edited radius never takes effect (`tools/save_format.json`'s restore rules).

`WriteSaveRecord` and `ReadSaveRecord` are the one place that says which game variable goes to which field;
`tools/save_format.py` reads them and the record types, and the build fails when the two directions disagree.

## How the game uses it

The save menu (`src/interface/save_menu.c`) has three modes, `gMenuState & SAVE_MODE_MASK`, set by `EnterSaveMode`:

- **Load** (`SAVE_MODE_LOAD`): the title's Continue. A on a row: `LoadSaveSlot` reads the note's data part into
  `gPakReadBuffer`, copies it into `gSaveData`, and `ReadSaveRecord` copies both parts into the game state.
- **Save** (`SAVE_MODE_SAVE`): after the inn's rest (the inn's Yes sets `GAME_STATE_SAVE_MENU` with the transition; the
  rest restores HP and MP, advances the time of day and sets the respawn place, then the save mode opens). A on a save
  asks first (prompt 4), then overwrites it; a new row takes a new note (`AllocateSaveNote`, two pages) while the pak
  has room. With too little room for a new note (seen with one free page) the mode opens on prompt 21 (a new save does
  not fit, overwrite one) when the pak holds saves of the game, else on prompt 20. `SaveToPak` writes the record and the
  data with two `WritePakNote` calls.
- **Delete** (`SAVE_MODE_DELETE`): the title's third choice. A on a row asks (prompt 5); Yes leads to `DeleteSaveSlot`,
  which deletes the note through `DeleteSaveNote` (osPfsDeleteFile).

On the title the stick's x moves between New, Continue and Delete (`gTitleChoice`: `TITLE_CHOICE_NEW_GAME`,
`TITLE_CHOICE_CONTINUE`, `TITLE_CHOICE_DELETE`); the D-pad does not.

When the menu opens (`OpenSaveMenu`), `ScanControllerPak` reads the pak's 16 notes (osPfsFileState) and keeps those with
the game's codes and name, and `ScanSaveList` reads each one's record into `gSaveList`. The name test is `CompareBytes`,
which makes n + 1 comparisons: it compares 17 bytes, the name's 16 and then `gSaveNoteName[16]` (0x30, the first byte
after the name) against the stack byte after `OSPfsState.game_name`, which osPfsFileState never writes. A note counts as
the game's while that byte is not 0x30 (0x00 in ares). Pak errors go through `PakErrorCode` to the menu's prompts. Its
repair action (`RepairSaveSlot`, `RepairPak`), after `PFS_ERR_ID_FATAL`: a Rumble Pak or a Transfer Pak (osMotorInit,
osGbpakInit) gets `PFS_ERR_CONTRFAIL`; otherwise osPfsInitPak runs again and, unless it reports no pak, a new pak or a
device error, osPfsRepairId repairs the ID (after a 0 too). Any other error is answered with osPfsInitPak.

### The save pages' state

`gSaveMenuState` (`SAVE_MENU_` in `src/interface/save_menu.h`) runs the pages: `src/interface/save_menu.c` reads and
writes it, `src/interface/start_menu.c` clears it and reads `SAVE_MENU_LOADED`. `EnterSaveMode`, the only writer of
`MENU_SAVE`, starts it at `SAVE_MENU_PAK_INIT`.
1. **The check:** the first frame draws "checking the Controller Pak" (`SAVE_MENU_MESSAGE`); the next runs
   `OpenSaveMenu` (`SAVE_MENU_OPEN`). With `SAVE_MENU_PAK_INIT` it initialises the pak (`osPfsInitPak`; a new pak,
   `PFS_ERR_NEW_PACK`, is accepted; on `PFS_ERR_ID_FATAL` a Rumble or Transfer Pak that answers counts as no Controller
   Pak, `PFS_ERR_NOPACK`), scans it and shows the list or a prompt. `OpenSaveMenu`'s error code is set only under
   `SAVE_MENU_PAK_INIT`, which every way into it sets.
2. **The steps** (`SAVE_MENU_STEP`, one each frame): the list (`SAVE_STEP_LIST`; `SAVE_MENU_LOWER_ROW` while its cursor
   is on the lower of its two rows), a prompt (`SAVE_STEP_PROMPT`), the load, the save, the erase and the repair (each
   under its progress message), and the list's short pause after it scrolls (`SAVE_STEP_PAUSE`).
3. **The end:** `SAVE_MENU_CLOSE` closes the Start menu, which then goes to play (a save, or a load that set
   `SAVE_MENU_LOADED`) or to the title. A restart clears `SAVE_MENU_OPEN` and sets `SAVE_MENU_PAK_INIT`: the check runs
   again.

The prompts (`gSavePrompt`, `SAVE_PROMPT_`, named by what their texts say; 0 to 3 are the choice labels). The two text
tables (`gSaveModePromptTexts` in save mode, `gTitleModePromptTexts` in the title's) share every text but 6, 7 and 18,
whose separate copies are byte for byte the same. After a 10-frame delay a prompt that asks opens its choice box
(`SAVE_MENU_CHOICE_SHOWN`), A or B pressed or not (they add the decide sound; 18's opens a frame later when one is
pressed as its delay runs out): Repair / Reconnect (`SAVE_MENU_REPAIR_BOX`) for a damaged pak, else Yes / No with the
quill on Yes for 4, 5, 6 and 18, on No for the others. A prompt that only informs waits for A. In a box the stick moves
the quill once per push (`SAVE_MENU_STICK_HELD`) and A answers:

| Prompt | Shown by | A on Yes (Reconnect) | A on No (Repair) | B in the box |
|---|---|---|---|---|
| 4 overwrite | A on a used row (save mode) | save | back to the list | back to the list |
| 5 erase | A on a row (erase mode) | erase | back to the list | back to the list |
| 6 repair | Repair on 17 | repair | prompt 7, whose No then restarts with the pak re-checked | none |
| 7 quit | B or Start on the list; No on 6 | close | back to the list (a restart after No on 6) | none |
| 8 connect a pak | no pak (load, erase, the steps' errors) | A: close | | |
| 9, 10 no Eltale data | the pak holds no save (load, erase) | A: close | | |
| 11 no game data | a load's error 4 | A: close | | |
| 12 nothing to erase | an erase's error 4 | A: close | | |
| 13 no pak | no pak (save mode) | close | restart | none |
| 14 no save data | a save's error 4 | restart | prompt 15 | none |
| 15 another pak to save | No on 14 or 21 | restart | close | none |
| 16 (blank) | set by a repair's error 3, never shown (below) | (A: close, unreached) | | |
| 17 pak damaged | the other errors | prompt 18 | prompt 6 | none |
| 18 connect another | Reconnect on 17 | restart | close | none |
| 19 (blank) | no code | A or B: restart | | |
| 20 no space | save mode, a full pak without the game's saves | A: close | | |
| 21 overwrite only | save mode, a full pak with the game's saves | the list | prompt 15 | none |
| 22 erase another | an erase done | restart | close | none |
| 23 continue | a save done | restart | close | none |
| 24 no space (help) | after a repair, the pak still full (load, erase) | A: restart | | |

A load that succeeds sets `SAVE_MENU_LOADED` and closes. A repair, done or failed, restarts; the prompt a failure sets
(16 for error 3, 8 with no pak, else 17) gives way to the one the restart's check sets, or to the list, so prompt 16 is
never shown. The No to prompt 7 after a declined repair sets `SAVE_MENU_MESSAGE` as it restarts (it is the one No that
finds `SAVE_MENU_PAK_INIT` set: 4 and 5 come only from the list), and a failed repair leaves it set. The progress box is
then drawn once more with the message it last held, and the menu reopens the next frame without the check message's
frame.

## The boot-time Controller Pak manager

`pak_menu_module` (ROM 0xDA4570-0xDAB5F0, `src/interface/pak_menu/pak_menu.c`) is the menu the game shows before its
title. `mainproc` copies the module to 0x80100000 (the RAM `gameplay_common` takes later) by its ROM symbols, then calls
`ControllerPakMenu` before the scheduler starts. It reads the pads itself and draws by the CPU into two framebuffers
(0x80200000 and 0x80225800, cleared first). Its results (0 nothing to do or a pak error, 2 a good pak without Start, 3
left by the player) are not read by `mainproc`.

It returns at once with no controller, with no pak on the game's controller, with a Rumble Pak or a Transfer Pak (told
apart only after osPfsInitPak's `PFS_ERR_ID_FATAL`), or on another pak error. It shows the menu when Start is held at
power-on, and on its own when a memory pak's ID area is damaged. Its eleven states (`gPakMenuState`, the entry's jump
table; `PAK_MENU_`), read from its code; each was also run in ares (`_DELETE_FAILED`, `_NO_PAK` and `_REPAIR_FAILED` by
replacing a libultra call's result, below):

| State | Screen | What it does |
|---|---|---|
| `PAK_MENU_SCAN` (0) | none | scans the pak: osPfsNumFiles, osPfsFileState for 16 notes, osPfsFreeBlocks; on `PFS_ERR_NEW_PACK` re-inits |
| `PAK_MENU_TOP_ROW` (1) | the top row: ノートを選ぶ / 終了 | A on the left: `_NOTES`; A on the right or B: return 3 (with no notes the hand stays right) |
| `PAK_MENU_NOTES` (2) | the note list | up and down move the hand over six rows and scroll the 16 notes; A on a note in use: `_NOTE_CHOICES`; B: `_TOP_ROW` |
| `PAK_MENU_CONFIRM_DELETE` (3) | `gPakMenuDeleteMessage` (データを消去します。よろしいですか？), はい / やめる | the hand starts on やめる; A on はい: osPfsDeleteFile, then `_NOTES` (`_TOP_ROW` with no note left), `_NO_PAK` on `PFS_ERR_NOPACK`, else `_DELETE_FAILED`; A on やめる or B: `_NOTE_CHOICES` |
| `PAK_MENU_NOTE_CHOICES` (4) | the note's row: 消去 / キャンセル | A on 消去: `_CONFIRM_DELETE`; A on キャンセル or B: `_NOTES` |
| `PAK_MENU_DAMAGED` (5) | `gPakMenuDamagedMessage` (the pak is damaged; repair it?) | A on the left: osPfsRepairId each frame until it succeeds (`_REPAIRED`), the pak goes (`_NO_PAK`), or 181 tries (`_REPAIR_FAILED`); the right: `_REPAIR_DECLINED` |
| `PAK_MENU_REPAIRED` (6) | (`_DAMAGED`'s last frame) | osPfsInitPak until 0 (`_SCAN`), `PFS_ERR_NOPACK` (`_NO_PAK`) or 181 tries (`_REPAIR_FAILED`) |
| `PAK_MENU_DELETE_FAILED` (7) | `gPakMenuDeleteErrorMessage` | A: osPfsInitPak until 0 (`_SCAN`), damaged (`_DAMAGED`) or no pak (`_NO_PAK`) |
| `PAK_MENU_NO_PAK` (8) | `gPakMenuNoPakMessage` | the left: osPfsInitPak until a pak answers (`_SCAN`, or `_DAMAGED`), asking again after 181 tries; the right: return 3 |
| `PAK_MENU_REPAIR_DECLINED` (9) | `gPakMenuRepairDeclinedMessage` | the left: osPfsInitPak until it is `_SCAN`, `_DAMAGED` or `_NO_PAK`; the right: return 3 |
| `PAK_MENU_REPAIR_FAILED` (10) | `gPakMenuRepairFailedMessage` | as `_REPAIR_DECLINED` |

A pak pulled out is noticed in `_TOP_ROW` to `_NOTE_CHOICES` (osContStartQuery each frame: `_NO_PAK`); elsewhere only by
the next pak call's `PFS_ERR_NOPACK`.

The stick and the C buttons move the hand (the module folds the stick into the C buttons' bits); the D-pad does nothing.
Up and down repeat after 32 frames, then every eighth. `_DELETE_FAILED`, `_REPAIR_DECLINED` and `_REPAIR_FAILED` retry
osPfsInitPak without a limit while it returns something other than 0, 1 or 10.

Seen in ares: a deletion through `_CONFIRM_DELETE` (one of two saves deleted, the pak's file system intact, 121 free
pages), and a damaged pak repaired (both saves kept; the repaired ID blocks differ between runs only in osPfsRepairId's
time-based serial and their checksums). Also seen in ares: a damaged pak's repair declined (`_REPAIR_DECLINED`: 再接続 asks
osPfsInitPak again, still damaged: `_DAMAGED`; 終了 returns 3; the pak left as it was); `_DELETE_FAILED`, `_NO_PAK` and
`_REPAIR_FAILED`, each reached by replacing one call's result (osPfsDeleteFile's by `PFS_ERR_INCONSISTENT`, `_SCAN`'s
osPfsNumFiles's by `PFS_ERR_NOPACK`, osPfsRepairId's by `PFS_ERR_CONTRFAIL` for its 181 tries) or by setting the pad
status's pull bit (`_NO_PAK` the next frame), with the messages and exits the table gives (the calls whose results were
replaced had run: that delete deleted, that repair repaired).

The module's .bss (0x80107080, 0x280 bytes) is neither copied nor cleared: it starts with what RAM held. `_SCAN` resets
the list's row and scroll. On the path straight to `_DAMAGED` (a damaged pak at power-on), that state marks every note
unused before it draws, but the scroll and the dialog's choice are what RAM left (zero in ares); a scroll above 10 would
make `PakMenu_DrawNoteRow` read past the 16-entry arrays. A port should clear the module's state before the first call.

Fifteen of its sixteen functions are C (one an empty function nothing calls); the entry is the original assembly.
`PakMenu_DrawText` draws the game's text codes with the CPU, the twin of `DrawString` in `src/interface/text.c`: a row
select picks a strip of the font sheet, `{font N}` and `{spacing N}` stay in force across calls (its two statics, never
reset), and a palette code does nothing (it draws in `gPakMenuTextPalette`).

The module is relocatable: a build that grows its first function moves every function, the jump table, the data and the
.bss, and the sprite lists' 668 pointers, the palette pointer and the entry's call follow (checked statically and in
ares).

The module's data is typed, and is the unit's own .data as in the original, which compiled it into one unit with the
code (IDO starts and pads a unit on 16 bytes, and these records lie on 4- and 8-byte boundaries): `pak_menu.c` includes
the records `./configure` writes from the ROM (`assets/interface/pak_menu/pak_menu_data.textrecords.inc.c`: the five
sprite lists, the six messages as texts in `pak_menu_data.strings.txt`, the frame count, the frame buffers' two fixed
addresses, the font metrics, and its 37 images and 17 palettes as PNG-backed arrays, [ASSETS.md](ASSETS.md)). The up
arrow's record draws 16 x 22 from a 16 x 15 image, so the 7 rows under the arrow are the down arrow image's first 7: the
dot below it, as the original draws it (seen in ares: with the list scrolled, the drawn arrow matches those 22 rows'
bytes pixel for pixel).

`tools/check_pak_menu_data.py` (run by `configure`) fails when the module's typed data or its remaining assembly names
any symbol but its own and five known outside names (main's three controller variables, the font sheet, the clear loop's
stride as a fixed address) besides libultra's calls.

## Tools

- `tools/save_format.py`: derives the format from this source (the constants, the record types' layout, the copies in
  `WriteSaveRecord` / `ReadSaveRecord`, the note name from the ROM) and checks it: the parts fit, they do not overlap,
  every saved field is restored alike. `--write` writes `tools/save_format.json`; `--check` compares, and the build runs
  it before the link (`build/check_save_format.ok`).
- `tools/save_format.json`: the note's identity, the parts, every field with its offset, type and size (46 leaves), and
  the restore rules: the definition for other tools and for ports.
- `tools/eltale_save.py COMMAND IMAGE [options]`: reads a Controller Pak image (a raw 32 KiB pak: ares's `<rom>.pak`,
  Project64's `.mpk`; or a Mupen64Plus `.mpk` of four paks, `--pak 0-3`). `check` (the file system: the ID blocks, the
  inode table and its copy, the note table, the chains), `list`, `show [--json]`, `export` and `import` (a note as a
  file), `set PATH=VALUE` (a field by its JSON path), `scrub` (zero the tails and the unused bytes). An edit changes
  only the note's pages, checks the image afterwards and keeps a `.bak` beside it. `tools/test_eltale_save.py` runs its
  19 cases on synthetic images.

## Original and modified builds

Checked in ares (a build where 16 KB more .bss moves every save variable after `gDust`, among them the save list, the
save data, the buffers, `gInventory` and the controllers' state):

- the original: two saves, an overwrite and the loads, every saved field restored (field by field against the RAM before
  the save); a deletion from the title; a full pak (prompt 21); a damaged pak (the boot manager);
- the modified build: its own save and load; its save loaded by the original, and the original's two saves loaded by it,
  every field restored; the boot manager's repair;
- a save edited by `tools/eltale_save.py` and loaded: the game shows the edited values.

The format does not depend on where the save state lives in RAM: the tails differ with the layout, and nothing reads
them. What a modified build must keep for its saves to stay compatible:

- the note's identity (codes, name, two pages) for old saves to be listed;
- the parts' offsets and sizes, and each field's offset and type (`tools/save_format.py` shows a change as a new
  definition: compare the JSON);
- `SaveSlot` within 0x80 bytes and `SaveData` within 0xE0 (the build fails otherwise). Growing a record needs the note's
  free bytes (0x160 on) or a larger note, and a version of its own: the original has none ("To save more", below).

### To save more

A new field needs its two copies, in `WriteSaveRecord` and `ReadSaveRecord` (the build stops when the two disagree), and
room in the buffer its part is read into. Three more rules hold for any new or longer field:
1. **Every read and write of a note starts at a multiple of 32 bytes and is a multiple of 32 long.** The pak library
   refuses any other (`osPfsReadWriteFile` returns 5), and the save pages then tell the player that the pak is damaged.
   `tools/save_format.py` does not check this.
2. **What an old save does not have is not zero.** The note's last 0xA0 bytes were never written, and the 0x18 bytes
   after each record are whatever lay in RAM. So a new field there cannot be told from noise, and neither can a version
   number.
3. **A field keeps its place.** Anything put before another field moves it, and an old save is then read wrongly. The
   inventory stands before the story flags, so a longer one has to go on somewhere else.

**A place for a version.** `stats.unk35`, `unk36` and `unk37`, the last three bytes of Brian's stats, start at 0 in a
new game (`gNewGameStats`), and no code writes them. They are 0 in every save the original game has made, so a modified
build can mark its own saves there.

**An example, built and played: 200 items.** With `INVENTORY_SIZE` at 200, `gInventory` grows to 201 bytes, 200 items
and the end byte. The save keeps its form, with a third part added:
- **The data part stays as it is:** `SaveData.inventory` holds the first 150 items and then the end byte, 0xFF.
  `WriteSaveRecord` copies 151 bytes as they lie, and the last of them is now the 151st item, so write 0xFF over it
  after the copy. Otherwise the original game's item bar, which reads that byte, can point to an item that is not there.
- **Items 151 to 200 go into a third part** at 0x160 (a multiple of 32, within the note's 0x200 bytes), 0x40 bytes long,
  with a checksum. Set the mark in `stats.unk35`. The part needs calls of its own, `WritePakNote` in `SaveToPak` and
  `ReadPakNote` in `LoadSaveSlot`. It needs no buffer of its own: `gPakReadBuffer` is free by then.
- **When loading,** let `ReadSaveRecord` copy the 151 bytes as before. Then, if the mark is there and the checksum is
  right, copy the third part to items 151 to 200; otherwise fill them with 0xFF. Set the end byte last. Old saves so
  load as they did.
- **The way back.** The original game loads such a save too: it reads the first 150 items and leaves the rest. If it
  saves the game again, the mark goes along, being a part of Brian's stats, but the original writes no third part: in a
  new note there is noise in its place, and in the old one the items of the earlier save. The checksum finds the first.
  Let it cover the other two parts as well, the 0x68 and 0xC8 bytes of them that mean something, and it finds the
  second. (When a game is loaded, the first part is already in `gSaveList`.)

What else follows `INVENTORY_SIZE`, and what does not, is in [INTERFACE.md](INTERFACE.md), "What an item's record
moves". The changes:

```c
/* src/interface/interface_types.h: 150 and 141 before */
#define INVENTORY_SIZE        200
#define DROP_INVENTORY_LIMIT  191

/* src/interface/save_format.h, after SAVE_DATA_BYTES */
#define SAVE_MORE_OFFSET 0x160      /* this build's third part, behind the data */
#define SAVE_MORE_BYTES  0x40
#define SAVE_MORE_SUM    0x3C       /* where its checksum stands in it */
#define SAVE_MORE_MARK   0xE7       /* in stats.unk35 of a save that has the part */
#define SAVE_DATA_ITEMS  150        /* the items SaveData.inventory holds before its end byte */
#define SAVE_MORE_ITEMS  (INVENTORY_SIZE - SAVE_DATA_ITEMS)

/* src/interface/save_menu.c, before LoadSaveSlot */
/* The checksum: over the record, the data and the further items in gPakReadBuffer. It starts from a number that is not 0,
 * so that a part full of zeros does not pass. */
static u32 SaveMoreChecksum(s32 slot) {
    u8* p;
    u32 sum;
    s32 i;

    sum = 0x2F6B1C95;
    p = (u8*)&gSaveList[slot];
    for (i = 0; i < (s32)sizeof(SaveSlot); i++) {
        sum = ((sum << 5) | (sum >> 27)) + p[i];
    }
    p = (u8*)&gSaveData;
    for (i = 0; i < (s32)sizeof(SaveData); i++) {
        sum = ((sum << 5) | (sum >> 27)) + p[i];
    }
    for (i = 0; i < SAVE_MORE_SUM; i++) {
        sum = ((sum << 5) | (sum >> 27)) + gPakReadBuffer[i];
    }
    return sum;
}
/* Puts the third part together in gPakReadBuffer, once WriteSaveRecord has filled the other two. */
static void WriteMoreItems(s32 slot) {
    s32 i;

    for (i = 0; i < SAVE_MORE_SUM; i++) {
        if (i < SAVE_MORE_ITEMS) {
            gPakReadBuffer[i] = gInventory[SAVE_DATA_ITEMS + i];
        } else {
            gPakReadBuffer[i] = 0;
        }
    }
    *(u32*)&gPakReadBuffer[SAVE_MORE_SUM] = SaveMoreChecksum(slot);
}
/* Takes the further items from the third part in gPakReadBuffer if the save has one and it is right, else none. */
static void ReadMoreItems(s32 slot) {
    s32 right;
    s32 i;

    right = FALSE;
    if (gSaveList[slot].stats.unk35 == SAVE_MORE_MARK) {
        if (*(u32*)&gPakReadBuffer[SAVE_MORE_SUM] == SaveMoreChecksum(slot)) {
            right = TRUE;
        }
    }
    for (i = 0; i < SAVE_MORE_ITEMS; i++) {
        if (right) {
            gInventory[SAVE_DATA_ITEMS + i] = gPakReadBuffer[i];
        } else {
            gInventory[SAVE_DATA_ITEMS + i] = ITEM_NONE;
        }
    }
    gInventory[INVENTORY_SIZE] = ITEM_NONE;     /* the end byte */
}

/* LoadSaveSlot, after gSaveData = *(SaveData*)gPakReadBuffer; */
    if (err == 0 && gSaveList[gSaveSlotCursor].stats.unk35 == SAVE_MORE_MARK) {
        err = ReadPakNote(gControllerChannel, gSaveSlots[gSaveSlotCursor * 2], SAVE_MORE_OFFSET, SAVE_MORE_BYTES, gPakReadBuffer);
    }
/* and after ReadSaveRecord(gSaveSlotCursor); */
        ReadMoreItems(gSaveSlotCursor);

/* SaveToPak, between the second WritePakNote and its if (ret != 0) */
    if (ret == 0) {
        WriteMoreItems(gSaveSlotCursor);
        ret = WritePakNote(gControllerChannel, gSaveSlots[gSaveSlotCursor * 2], SAVE_MORE_OFFSET, SAVE_MORE_BYTES, gPakReadBuffer);
    }

/* WriteSaveRecord, after s->stats = gBrianStats; */
    s->stats.unk35 = SAVE_MORE_MARK;
/* and before dst = &gSaveData.storyFlags; */
    gSaveData.inventory[SAVE_DATA_ITEMS] = ITEM_NONE;

/* src/interface/hud_items.c, AddItemToInventory, its last line: a gift does not ask for room, and must not overwrite the end byte */
    if (i < INVENTORY_SIZE) {
        gInventory[i] = itemID;
    }
```

**Seen in ares with this build.** A save that the original game had written loaded with its 14 items, and nothing behind
them. Two chests gave the items 150 and 151, the 151st worked from the item bar, and the bar scrolled to the 200th. The
game saved at an inn and gave all 200 back in their order. The original game loaded the same save with the first 150.
(Forced were the jumps between the rooms, and first 149, then 200 items put into the inventory.)

**`tools/eltale_save.py` knows the original's two parts only.** `scrub` zeroes everything behind them, the third part
too, and a value changed with `set` or in an exported file no longer agrees with the checksum. The save still loads
after that, without the items past the 150th.

## For a port

[PORTING.md](PORTING.md) collects what crosses systems: the two routes, what a runtime or a native port must supply, and
the findings a port must handle.

A save is 0x130 meaningful bytes (0x68 of record, 0xC8 of data), big-endian, written as 0x160 bytes of a 0x200-byte
note; the list is up to 16 notes. A port that stores notes as files can keep the note layout unchanged and replace
`ScanControllerPak`, `AllocateSaveNote`, `DeleteSaveNote`, `ReadPakNote`, `WritePakNote` and the pak calls of
`OpenSaveMenu` and `RepairPak` (osPfsInitPak, osMotorInit, osGbpakInit); the tails can be written as zeros. The boot
manager only maintains a real pak (deletion, repair) and can be left out where there is none. `tools/save_format.json`
gives every field for converting saves between a pak image and a port's files.

Five more places count on a pak, or on how the console's memory lies:
- **Two reads and writes are longer than the record they name.** `ScanSaveList` reads 0x80 bytes into
  `gSaveRecordBuffer`, which is 0x68 long, and `SaveToPak` writes 0x80 bytes from a `gSaveList` entry and 0xE0 from
  `gSaveData`, 0x68 and 0xC8 long. The console has other variables behind them, and the surplus is never read back. On a
  host, put a buffer of the full length between.
- **The byte order.** On a little-endian host the record's two- and four-byte fields have to be swapped as it is read
  and written. The data part is all bytes.
- **A note that cannot be made.** `AllocateSaveNote` returns a `u8`, so `SaveToPak` takes a failure for a file's number
  (marked `BUG` in the source). With files a full disk ends there: return an `s32`, and show the prompt for a damaged
  pak.
- **The intro asks for the pak** before its first picture (`Intro_Update`: none, full, or another one), and tries the
  Rumble Pak and the Transfer Pak. Without one, leave that step out: set `gIntroPakChecked`.
- **A controller has to be found.** `InitControllers` sets `gControllerChannel`. While that is -1 the start shows a
  picture that says so, and goes no further.

## Limits

- `ControllerPakMenu` is assembly in the original build: in C it gives the original's code only with an empty block
  before `_SCAN`'s `osPfsNumFiles` call. Its equivalent C (the non-matching configuration, PORTING.md) has the store
  before that call in the call's delay slot.
- The intro's "no pak" and "another accessory" paths were run by replacing the scan's result (`PakErrorCode` -2 and -3;
  the game then tries the Rumble and Transfer Paks itself), not with a pak removed. The question, its two answers (the
  request to connect a pak, then back; playing on) and the scene after them ran alike in the original and the
  non-matching build, screen for screen (the project's emulator harness, not part of this repository). The boot
  manager's `_DELETE_FAILED`, `_NO_PAK` and `_REPAIR_FAILED` were run only by replacing a call's result or setting the
  pull bit (above): a delete or a repair that fails, or a pak pulled out, on hardware were not.
- The 17-byte name test depends on a stack byte osPfsFileState never writes: zero in ares; real hardware is not checked.
- Project64's `.mpk` is read as a raw 32 KiB image; a file written by Project64 itself has not been tested.
