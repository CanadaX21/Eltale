# The interface: menus, items, the HUD and message windows, as the game uses them and as this source builds them

Eltale draws its interface in 2D over the scene: the Start menu's pages, the save pages, message windows, the HUD and
the item bar. This page describes where that code and data live, how the 2D layer draws, the Start menu and its
states, message windows, the save pages, the HUD, the inventory and item use end to end, how to change the interface's
data in this source, what a modified build must respect, the memory hazards the original carries, and what a port must
replace. The text encodings are [TEXT.md](TEXT.md); the save records and the Controller Pak are [SAVE.md](SAVE.md);
the battle's drop roll is [BATTLE.md](BATTLE.md).

## Where it lives

| Unit | Header | What |
|---|---|---|
| `src/game/hud.c` | `game/hud.h` | the HUD (`DrawHUD` and its parts), the HUD font (`DrawHUDText`), the inventory and the item code (`Inventory_Init` to `DrawItemBox`) |
| `src/game/start_menu.c` | `game/start_menu.h` | the Start menu: its pages, the sprite sheet (`DrawMenuSprite`), the background, the number drawing |
| `src/game/save_menu.c` | `game/save_menu.h` | the save pages (their screens; the records are SAVE.md's) |
| `src/game/message.c` | `game/message.h` | message windows (`OpenMessageWindow`, `DrawDialogueBox`) |
| `src/game/text.c` | `game/text.h` | `DrawString`, the dialogue font's drawing |

The data, all built from typed sources (`./configure` writes them from your ROM; [ASSETS.md](ASSETS.md)):

| Data | RAM | Source |
|---|---|---|
| main's interface block, its art | 0x80061850-0x8006C0C0 | 101 images and palettes in `assets/` (`ui_*.png`: 94 CI8 images, 7 TLUTs): the message window's palette and art, the menu sprite sheet's palette and its 90 blocks (78 images, 12 kept raw), the menu background, the Elements gauge |
| main's interface block, its texts and tables | 0x8006C0C0-0x8006CC80 | one C unit `assets/save_menu.textrecords.inc.c`, its texts in `assets/save_menu.strings.txt` |
| the HUD's constants and the item handler tables | 0x8004F2C0-0x8004F4D0 | `src/game/hud.c`'s .data |
| the window and menu tables | 0x80061650-0x80061850 | the .data of `src/game/save_menu.c`, `message.c`, `text.c`, `controller.c` |
| the HUD's art (in the cutscene bank, loaded at boot) | 0x8039ADB0-0x803A86F8 | images and palettes in `assets/` (`hud_*.png`) |
| the HUD's records and lists (cutscene bank) | 0x803A86F8-0x803AAA40 | a binary piece (not typed) |
| the item records, names and descriptions (cutscene bank) | 0x803AAA40-0x803AB390 | one C unit `assets/items.textrecords.inc.c`, its texts in `assets/items.strings.txt` |
| the item icons and their two palettes | ROM 0xD384B0-0xD3A8B0 (read by DMA) | `assets/item_icons/` |

The names are declared in `include/interface_data.h` (the typed units') and the units' own headers.

## How the 2D layer draws

- Coordinates are the 320 x 240 screen's; a texture rectangle (`gSPTextureRectangle`) takes them in quarter pixels.
- The art is colour-indexed: CI8 images with a 256-colour RGBA16 palette loaded as a TLUT (`gDPLoadTLUT_pal256`), and
  the HUD font in CI4 with 16-colour palettes. The Start menu sets its render state with `gMenuRenderDL` (main), the
  HUD with `gHudRenderSetup` (the bank).
- **The menu sprite sheet.** `DrawMenuSprite(kind, x, y, w, h)` draws `gMenuDigitTextures[kind]` (88 entries, NULL
  after them) on `gMenuSheetPalette`, sized by `gMenuSpriteSizes[kind]` ({w, h}). The sheet is 90 stored blocks, each
  closed by the asset tool's end command; an entry points at its block's start (`gMenuSprite00` to `gMenuSprite87`).
  Sprite 50's block stores 60 x 8 for a 60 x 7 view; ten kinds (2, 3, 8, 9, 31, 52, 53, 62, 64, 65) point at blocks
  of 8 stored bytes and are never drawn; two blocks no entry names.
- **The menu background**: four CI8 strips 64 wide (`gMenuBgTextures`, heights `gStripTexHeights` 32, 32, 32, 24) on
  `gBackgroundPalette` (`DrawMenuBackground`).
- **The Elements gauge**: per layer a palette and two halves (`gGaugePalettes`, `gGaugeTextures`), 25 x 50, layer 3's
  (the last drawn) 28 x 56 (`DrawElementGauge`).
- **The message window**: `gQuillPalette` and five textures (`D_800616D0` their images, `D_800616E4` their sizes): the
  16 x 16 frame tile, the 40 x 13 name plate, two 12 x 12 quill feathers, and a 1 x 1 entry whose 16 stored bytes are
  not an image of that size (kept raw).
- **The HUD's art** (the bank): the HUD sheet (CI8 176 x 74 on `gNumberPalette`: the compass, the HP and MP frame, the
  item box, the gems), the digit sheet (RGBA16 128 x 10), the info window (CI8 216 x 80 on `gInfoWindowPalette`: the
  element select, the monster card), the HUD font (CI4 144 x 45, four 16-colour palettes in `gHudFontPalettes`), the
  status symbols (CI8 128 x 64 on `gStatusSymbolsPalette`: the stat arrows, Miss!, Escape!), four markers (talk 64 x 29,
  object 16 x 30, spirit 24 x 30, enemy 24 x 42), each with its own palette. Code loads them through `HudImage` records
  (image, CI4 flag, width, height: `LoadHUDTexture`), the markers through the bank's display lists. Four spans nothing
  refers to are kept raw.

## The Start menu

`StartMenu` runs each frame while the game mode is the menu: it sets `gMenuRenderDL`, draws the background, then the
save pages (`MENU_SAVE`), a page turn (`MENU_TURNING_PAGE`, `TurnMenuPage`) or the page in `gMenuState & 3`:

| Page | Function | |
|---|---|---|
| 0 | `DrawStatusPage` | Brian's status |
| 1 | `DrawMapPage` | the map |
| 2 | `DrawElementsPage` | the elements and their gauge |
| 3 | `DrawEnvironmentPage` | the message speed and music volume sliders (`gMessageSpeedStops`, `gMusicVolumeStops`, knob sprites `gSliderKinds` 40, 39, 38) |

The stick right or R turns to the next page, the stick left or Z to the previous one (on the environment page, until A
starts setting a slider; on the map page, not while its free cursor is on). B or Start closes the menu
(clears `MENU_OPEN`) unless a page is turning, the save pages are open or a page holds them (`MENU_PAGE_MODE`); the game then returns to play, or, from the
save pages, by the save mode: a load returns to play when a save was loaded (`gSaveMenuState & 0x80`), else to the
title; a delete to the title; a save to play.

| `gMenuState` (`include/game/start_menu.h`) | |
|---|---|
| `MENU_PAGE` (bits 0-1) | the page: `MENU_PAGE_STATUS`, `_MAP`, `_ELEMENTS`, `_ENVIRONMENT` |
| `SAVE_MODE_MASK` 0x000C (bits 2-3; `include/game/save_format.h`) | with `MENU_SAVE`: the save mode (`SAVE_MODE_LOAD` 0, `SAVE_MODE_SAVE` 4, `SAVE_MODE_DELETE` 8) |
| `MENU_SHEET_TLUT` 0x0010 | the sprite sheet's palette is the loaded TLUT (cleared each frame and where another palette is loaded) |
| `MENU_PAGE_MODE` 0x0020 | a page's own mode holds B and Start: the map's free cursor (A toggles it), the sliders |
| `MENU_ROW_VOLUME` 0x0100 | the environment page's row: clear the message speed, set the music volume |
| `MENU_KNOB_MOVING` 0x0200 | the knob moves to its new stop |
| `MENU_STICK_HANDLED` 0x0400 | the environment page took the stick's push: no other until it returns |
| `MENU_SLIDERS` 0x0800 | the sliders are being set (A) |
| `MENU_TURN_BACK` 0x1000 | with `MENU_TURNING_PAGE`: the turn goes to the previous page |
| `MENU_TURNING_PAGE` 0x2000 | a page turns |
| `MENU_SAVE` 0x4000 | the save pages, with the save mode (`SAVE_MODE_`) |
| `MENU_OPEN` 0x8000 | the menu stays open |

## Message windows

`OpenMessageWindow(type)` takes the lines `gMessageLines` holds (copying 0x18 bytes of each: see the hazards) and
places the window by its type: `D_80061668[type]` (0 the lower place, 1 the upper, for the dialogue and the ending's
pages; entries 2 and 3 hold placements no caller passes, and 4 to 7 are zero, an inferred length). Type -1 is the
choice box `gChoiceBoxSize`, which the choice code sizes from its lines (height lines x 13 + 12, width the longest x
10 + 24); type -3 skips the copy and the placement; no caller passes -2.
The window's character delay starts at `D_80061660[0] + gMessageSpeed` (`D_80061660` = -1, 0, 1, 2, 4, 8, 16, 30); the codes
0xE1 to 0xE8 in a text set it to `D_80061660[c & 7]` times the message speed. `DrawDialogueBox` draws the window from the box textures and
animates the "more text" quill (`gQuillLift`, `gQuillWidth`, `gQuillShift`). An inn's Yes / No (enemy.c,
`NPC_TALK_INN`) points the two lines at `gSaveChoiceYes` and `gSaveChoiceNo` and sets `GAME_STATE_INN_CHOICE`.

## The save pages

The texts and their tables (the textrecords unit; every text named by what it says):

- `gSaveMessageTexts` and `gSaveMessageBoxes`, by `gSaveMessage`: the five progress messages (checking the
  Controller Pak, loading, saving, erasing, repairing).
- `gSaveModePromptTexts` (the save mode, after an inn's rest) and `gTitleModePromptTexts` (the title's load and erase
  modes), by `gSavePrompt`, with `gSavePromptBoxes`: entries 0 to 3 are the choice labels (Repair, Reconnect, Yes, No),
  drawn in every mode; 4 to 24 the prompts. The two tables differ only in prompts 6, 7 and 18, which point at separate
  copies of the same texts. Prompts 9 and 10 share one text; prompts 16 and 19 hold only the codes a text starts with.
  One text no table names (`gSavePromptNoEltaleDataUnused`) is prompt 9's with another last sentence.
- `gYesNoHandPositions`: the hand's positions, `[hand]` in the Yes / No box and `[hand + 2]` in the Repair / Reconnect
  box (hand 0 or 1).
- `gSavePlaceNames`: the save list's 17 place names, by the place `DrawSaveList` derives from a save's map and room;
  the table's last two entries are NULL.

What a save holds, the list, loads and deletes: [SAVE.md](SAVE.md).

## The HUD

`DrawHUD` and its parts in `src/game/hud.c`: the HP and MP gauge (`DrawHPMPGauge`), the spirit counters
(`DrawSpiritCounters`, `gSpiritGlowBits`), the compass (`DrawCompass`), the spell cross and banner (`DrawSpellCross`,
`DrawSpellBanner`, `gSpellCrossFlashPos`, `gElementColours`), the spirit gain window (`SpiritGainWindow`,
`gSpiritGainFlashPos`, `gSpiritMaxBits`), the markers over the talk, spirit, object, sign and enemy targets, the
escape label, the monsters' status icons and effects (`UpdateStatusVisuals`, `DrawMonsterStatusIcons`:
`gStatusIconBits`, `gStatusFxBits`, the bank's `gStatusIcons`, `gStatusFxModels`, `gStatusFxDefs`), the monster card,
the MISS icon, the spell labels (`DrawSpellLabel`: `gUnlearnedSpellName`, つかえません in the HUD font, for a spell not
learned yet; `gSpellLabelColours` by availability), and the HUD font (`DrawHUDText`, its palette
`gHudFontPalettes[colour]`). `ResetHUD` clears the freeze flags, the 2D offset and the clip rectangle
(`gClipLeft`..`gClipBottom`, which `DrawClippedTexRect` and `DrawTexturePart` keep to). The frame draws the HUD unless
`GAME_STATE_UNSET_4000` is set, which no code does, or once the last boss is beaten (`gFieldMode ==
FIELD_MODE_LAST_BOSS`, set by `OnBossDefeated`; the field's countdown then leads to the ending).

## Items, end to end

- **The inventory**: `gInventory[151]`, item ids, 0xFF empty: 150 slots the item code walks and a 151st byte
  `Inventory_Init` clears and the save keeps with them. `Inventory_Init` also reads the icons' two palettes (colour
  for the cursor's item, grey for the others) into `gInventoryPalette` (a RAM buffer right after the cutscene bank)
  and empties the eight-slot icon cache (`gVisibleInvItemIDs`, `D_8008C1B8`).
- **Getting one**: `AddItemToInventory`, from a pickup (a map object's `item`), a monster's drop (`itemDrop`; the
  roll is [BATTLE.md](BATTLE.md)'s) or an NPC of talk type 2 (`NPC_TALK_ITEM`: its `talkParam`, given while Brian holds
  none, `CountItem`). The game's data gives all 26: items 20 to 23 are
  bosses' drops (`gBossBaseData`'s `itemDrop`: bosses 0, 1, 2 and 4; a boss battle always rolls), 24 and 25 NPCs' gifts.
- **The records**: `gItemData`, 25 of them (item ids 0 to 24), `ItemData` {`canBeUsed`: `ITEM_USE_FIELD` 1,
  `ITEM_USE_BATTLE` 2, `ITEM_NOT_BOSS` 8; items 20 to 24 also carry 4, which no code reads; `type`: `ITEM_TYPE_NONE` 0, `ITEM_TYPE_HEAL` 1 (`itemArg1` HP, `itemArg2`
  MP), `ITEM_TYPE_WINGS` 2 (`itemArg1` the destination), `ITEM_TYPE_SPELL` 3 (`itemArg1` the spell); two fields no
  code reads}. The names and descriptions (`gItemNamePtrs`, `gItemDescriptionPtrs`, 26 each, the dialogue's encoding)
  and the icons (`item_icon_00` to `item_icon_31`, 16 x 16 CI8, 26 used) are by item id too.
- **The item bar** (`ItemMenu`, R): the items from `gItemScroll`, the cursor `gItemCursor`; an icon not in the cache
  is read from the ROM (`item_icon_palettes_ROM_START + 0x400 + id * 0x100`). A or Z uses the cursor's item.
- **Use**: `CheckIfItemUsable(id)` tests the record's use bit for the state (battle or field), then the type's check
  handler (`gItemCheckHandlers`: `NoEffectItem` never, `CheckIfHealingNeeded`, `CheckIfTeleportPossible`,
  `CheckIfSpellItemUsable`); a usable item starts Brian's use (`StartBrianUseItem`), whose state calls `UseItem(id)`,
  the type's use handler (`gItemUseHandlers`: `UseNoEffectItem`, `UseHealingItem`, `UseWings`, `UseSpellItem`). The
  call passes four arguments; each handler reads the two its prototype names (the table's entries are cast).
- **The Wings**: `gWingData[itemArg1]`, six destinations (map, submap, Brian's x, z and yaw).
- **The item lights**: `gItemEffectModels` and `gBaseItemLightRingData` (models, colours, flags, sizes) for
  `UseHealingItem` and `UseWings`.

## Changing the interface

- **Texts**: edit `assets/save_menu.strings.txt` or `assets/items.strings.txt` (each text under its `@NAME`, in the
  encoding [TEXT.md](TEXT.md) describes), keep the change with `python3 tools/asset_patches.py save <file>`, rebuild:
  `tools/text_build.py` encodes the file into `build/include/strings/<name>.h`, each text the initializer of its array.
  A text may change length: the arrays after it move and every pointer to one follows (shown on a lengthened Yes: both
  prompt tables' entry 2 read the new text, the 66 names after it moved, every table entry still starts a text). In
  the cutscene bank's item tail, only as long as the unit keeps its size (below).
- **Images**: edit the PNG (same size; a CI8 or CI4 image keeps its palette's indices, the PNG's colours are for
  viewing) and keep it the same way.
- **Records**: edit the textrecords C file (an item's use bits, type, arguments; a box; a table entry) and keep it.
- **Tables in C** (`src/game/hud.c`, `src/game/message.c`, `src/game/start_menu.c`, ...): ordinary source.

## Original and modified builds

The original build stays byte-identical. A modified build moves what follows any change of size, and the code's
references follow: in a modified build every reference into main and every ROM offset must move with what it names.
What does not follow:

- **The cutscene bank cannot grow**: `gInventoryPalette`'s RAM buffer begins at its end (0x803AC460), and the pieces
  after the item tail (`cutscene_bank_1`, `cutscene_bank_2`) are not typed. The item tail's texts may change length
  only while the unit keeps its size (0x950 bytes, its last 4 the pad): what one text gains another must give up (a
  text that keeps its 4-byte span is always safe); the records and the icons keep their sizes.
- **The HUD's records and lists** are a binary piece: their pointers to the art are numbers, so an image of the art
  must keep its size.
- **Item 25** has no record (below).

## Memory hazards

Verified in this source (leads from Acranon/eltale-decomp's list of retail overruns, their M2 and M3-M5):

| Hazard | The original | A modder or a port |
|---|---|---|
| `OpenMessageWindow` copies 0x18 bytes of every line; the inn's two choice lines are 8-byte texts (`gSaveChoiceYes`, `gSaveChoiceNo`) | reads 16 bytes past each; nothing after a text's end mark is drawn | a port with bounds faults: copy to the end mark, or pad the two texts to 24 bytes |
| item 25 (闇の牢獄のカギ, given by `gMap34Npcs[0]`) has no `ItemData` record | `gItemData[25]` reads the first item name's bytes: `canBeUsed` 0xA0C0, the name's `{pal 0}{font 0}`, has no use bit, so the item is never usable and the handler tables are never indexed with its `type` (0x9119) | a first name opening with other codes can make it usable and call through `gItemCheckHandlers[0x9119]`. A port can add the record; an N64 build has no room for one (the bank cannot grow): make room inside the unit (the texts' 4-byte spans must give up at least 8 bytes: the record's 12 less the unit's 4 bytes of pad; nothing after the records needs more than 4-byte alignment) or keep the first name's opening codes |
| `gFontMetrics` has one entry; `{font N}` sets `gFont` to any N below 16 | every font code in the game is `{font 0}` | a text with another font code reads its glyph sizes from what follows the table (16 bytes a font): fonts 1 to 7 from `gMenuRenderDL`, 8 from its end and `D_800617E8`, 9 and 10 from `D_800617E8` and the unit's pad, 11 to 14 from controller.c's note templates, 15 from `gQuillPalette` |
| ten sprite kinds point at 8-byte blocks | no `DrawMenuSprite` call passes them, nor `DrawMenuNumber` and `DrawMenuNumberZeros` (kinds 10 to 19 and 72 to 81) | drawing one reads the following blocks as pixels |
| the save parts are written 0x18 bytes past their variables | as [SAVE.md](SAVE.md) states; the loads never read the tails | write the tails as zeros |

## For a port

- The 2D layer is texture rectangles on a 320 x 240 screen with colour-indexed art: a renderer needs TLUT lookup (CI8
  with 256 colours, CI4 with 16), the RDP's rectangle sampling (the window frame and the menu background tile; the HUD
  sheet is read in sub-rectangles) and the two render setups (`gMenuRenderDL`, `gHudRenderSetup`).
- The typed images and palettes are PNGs and the texts strings files in this source: a port can load them from there.
  The bank's HUD records and lists piece still holds the HUD font's fourth palette and two intensity textures as bytes.
- The hazards above (the inn's copy, item 25, the font table) must be kept harmless.

## Not covered, and known limits

- The cutscene bank's HUD records and display lists (0x803A86F8-0x803AAA40, with two intensity textures inside) are a
  binary piece; the data of dust.c, encounter.c and screen_fade.c beside hud.c's too (not interface units).
- The Start menu's pages are named here by their functions; their layouts are in the code.
- Numbers kept, with the reason: the message windows' flags (this work did not trace them; `src/game/message.c` holds
  their uses), and item ids (no code names one: the records, the texts and the game's data give them; Items above).
- Whether the item code is a unit of its own (a cut at ROM 0x25B20, between the HUD and `Inventory_Init`) is not
  settled: hud.c's .bss has 14 bytes no code names exactly where a unit's padding to 16 would fall, which favours the
  cut; the .data and .rodata fit either reading ([ARCHITECTURE.md](ARCHITECTURE.md), "Cuts the code does not settle").
- Whether main's texts and tables, and the bank's item tail, are one unit each is not settled either: one unit fits
  the bytes, and IDO's rules also allow a split at any text that starts on a 16-byte boundary (11 in main's, 12 in
  the bank's, and after `gWingData`). One unit each is kept, the simplest reading.
